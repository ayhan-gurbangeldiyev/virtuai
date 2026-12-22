"""Cards must publish through the same faithfulness gate as every other post.

Regression: card_scheduler used the base PostizClient, so a card could reach
Postiz without a signed PASS. No network, no LLM: Postiz and the gate are stubbed.
"""
import asyncio
import datetime as dt

import pytest

import lg.card_graph as graph
import tools.card_scheduler as cs
from tools import guarded_postiz as gp

WHEN = dt.datetime(2026, 6, 14, 11, 0, tzinfo=dt.timezone.utc)
PERSONA = {"id": "p1", "owner_user_id": "u1"}
CARD = {
    "kind": "dictionary", "image_url": "https://example.invalid/card.png",
    "caption": "Token — metnin en küçük parçası", "key": "token",
    "main": "Token", "sub": None, "gate_reason": "", "model": "stub",
    "tokens": 0, "attempts": 1,
}


@pytest.fixture
def postiz(monkeypatch):
    """Record what would reach Postiz and which draft rows would be written."""
    seen = {"uploads": 0, "batches": [], "drafts": []}

    def upload(self, url):
        seen["uploads"] += 1
        return {"id": "media-1", "path": url}

    def schedule(self, posts, scheduled_at):
        seen["batches"].append([p.provider for p in posts])
        return [{"postId": "post-1"}]

    # Stub the base client underneath the guard, so the guard itself still runs.
    base = gp.GuardedPostizClient.__mro__[1]
    monkeypatch.setattr(base, "upload_image_url", upload)
    monkeypatch.setattr(base, "schedule_posts", schedule)
    monkeypatch.setenv("POSTIZ_PUBLISH_ALLOW_NON_UI", "true")
    monkeypatch.setattr(gp, "_persist_verdict", lambda *a, **k: None)
    monkeypatch.setattr("tools.alerter.send_alert", lambda *a, **k: None)
    monkeypatch.setattr(cs, "_integration_id", lambda owner, plat: f"int-{plat}")
    monkeypatch.setattr(cs, "_safe_log", lambda *a, **k: None)
    monkeypatch.setattr(graph, "_safe_log", lambda *a, **k: None)
    for mod in (cs, graph):
        monkeypatch.setattr(mod, "write_card_drafts",
                            lambda **k: seen["drafts"].append((k["status"], k["postiz_post_id"])))
    return seen


def _gate(monkeypatch, verdict):
    async def fake(draft_text, source_raw_content, *, path, draft_id, **_):
        token = gp._sign_token(draft_id, draft_text) if verdict == "PASS" else None
        return gp.GateOutcome(draft_id=draft_id, path=path, verdict=verdict, token=token)
    monkeypatch.setattr(cs, "assert_publishable", fake)


def test_card_without_source_is_refused(postiz):
    # Runs the real assert_publishable: no source text means no PASS.
    with pytest.raises(gp.GuardedPublishRefused):
        asyncio.run(cs.publish_card_to_postiz(CARD, WHEN, PERSONA))
    assert postiz["uploads"] == 0 and postiz["batches"] == []


def test_passing_card_is_scheduled_once_for_all_platforms(postiz, monkeypatch):
    _gate(monkeypatch, "PASS")
    post_id = asyncio.run(cs.publish_card_to_postiz(CARD, WHEN, PERSONA, news_source="kaynak"))
    assert post_id == "post-1"
    assert postiz["uploads"] == 1
    assert postiz["batches"] == [list(cs.CARD_PLATFORMS)]


@pytest.mark.parametrize("verdict, expected", [
    ("PASS", ("auto_scheduled", "post-1")),
    ("HARD_BLOCK", ("pending_review", None)),
])
def test_batch_and_graph_record_the_real_status(postiz, monkeypatch, verdict, expected):
    _gate(monkeypatch, verdict)

    async def produce(*a, **k):
        return dict(CARD)
    monkeypatch.setattr(cs, "produce_card", produce)
    monkeypatch.setattr(cs, "cards_publish_enabled", lambda: True)
    monkeypatch.setattr(cs, "init_run", lambda *a, **k: None)
    monkeypatch.setattr(cs.time, "sleep", lambda s: pytest.fail("a refusal must not be retried"))

    asyncio.run(cs._run_card_batch("acc", PERSONA, source="companion", kinds=["dictionary"],
                                   times=[WHEN], news_source="kaynak"))
    asyncio.run(graph.node_publish({
        "account_id": "acc", "card": dict(CARD), "persona": PERSONA, "publish_enabled": True,
        "scheduled_at": WHEN.isoformat(), "news_source": "kaynak",
    }))
    assert postiz["drafts"] == [expected, expected]
