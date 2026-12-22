# VirtuAI

A multi-agent LLM system that spots a trend, plans the content, drafts it and checks it before a person approves it.

**[See how it works](https://ayhan-gurbangeldiyev.github.io/virtuai/)** · [Case study](https://ayhangurbangeldiyev.com/work/virtuai)

Built by a team of three as a capstone project at Bahçeşehir University, 2026. I designed the service architecture and built the agent orchestration. The app inside the project is called TypeHype.

## Capabilities

- A React interface and FastAPI backend for trend and content workflows
- Sequential CrewAI agents for trend selection and content planning
- Style-aware RAG: past posts retrieved with pgvector similarity and additional ranking signals
- Account-scoped agent memory with a semantic-recall integration
- Draft review and a guarded Postiz integration for scheduling content
- An MCP endpoint exposing selected application tools

## Architecture

```text
Trend signals + account context     Style examples + agent memory
              |                                  |
              v                                  v
  CrewAI: TrendScout -> Planner <--------- Retrieval and context
              |
              v
  Content generation -> compliance checks
              |
              +--> optional visual / video steps
              |
              +--> dry run / skip / failure
              |
              +--> draft review or configured publishing via Postiz
```

The CrewAI crew runs two sequential tasks: TrendScout selects a trend and Planner prepares the content brief. The surrounding flow handles generation, compliance checks and publishing so the crew can focus on selection and planning.

An optional LangGraph execution path wraps the content flow in a state graph with checkpoint and resume support. It is enabled through configuration and is not used for every run. A separate executive graph coordinates role-based decisions and can interrupt for human approval.

Style retrieval embeds the topic and searches stored examples by vector similarity. It can also combine similarity with engagement and other ranking signals. Agent memory is a separate integration. The planner can query account-scoped memory through a semantic-recall tool.

Review and publishing behavior depends on configuration. The publishing wrapper checks gate outcomes before scheduling. Non-UI publishing requires an explicit configuration override. The RSS GitHub Actions workflow supports manual dispatch. Its former schedule is disabled.

## Technology

| Responsibility | Technologies |
| --- | --- |
| Frontend | React, React Router, Supabase client |
| Backend and APIs | Python, FastAPI, MCP |
| Agent orchestration | CrewAI, optional LangGraph execution path |
| Database and retrieval | Supabase, PostgreSQL, pgvector |
| Integrations | Postiz, Xquik |
| Development and testing | pytest, GitHub Actions |

## Repository guide

- [`frontend/`](frontend/): interface and client-side application
- [`backend/`](backend/): API, services, migrations and tests
- [`hype_crew/`](hype_crew/): content agents, flow, memory tools and tests
- [`hype_exec/`](hype_exec/): separate executive graph and tests
- [`deploy/`](deploy/): service and timer definitions
- [`n8n/`](n8n/): workflow artifacts
- [`docs/`](docs/): technical documentation

## Setup and reproducibility

The project uses Python, Node.js and a Supabase project. Each workflow also requires configuration for its external services. Backend, content workflow and executive workflow dependencies are listed in separate requirements files. The root requirements file does not provide a complete backend installation.

Review the [backend environment example](backend/.env.example), [frontend environment example](frontend/.env.example) and [system guide](SYSTEM_GUIDE.md) before attempting setup. Use an isolated environment and avoid production credentials or live publishing accounts while exploring.

## Tests and limitations

Test code is available in [`backend/tests/`](backend/tests/), [`hype_crew/tests/`](hype_crew/tests/) and [`hype_exec/tests/`](hype_exec/tests/). The [faithfulness CI workflow](.github/workflows/faithfulness-ci.yml) defines a structural check and a separate benchmark. The benchmark requires external model access and can be skipped when credentials are unavailable. The repository also contains a [secret-scan workflow](.github/workflows/secret-scan.yml).

Known limits:

- A clean installation from scratch, the full migration sequence and the external integrations have not been verified.
- The code calls a `match_hype_memory` database function whose SQL is missing from the migrations.
- Passing tests do not show how well the models perform.

## Documentation and rights

- [System guide](SYSTEM_GUIDE.md)
- [System documentation](docs/SYSTEM_DOCUMENTATION.md)
- [Deprecated modules](docs/DEPRECATED_MODULES.md)
- [Project roadmap](docs/specs/ROADMAP.md)
- [Product requirements](memory/PRD.md)

All rights reserved. No open-source license is currently provided in this repository. Contact the project maintainers regarding reuse or redistribution.
