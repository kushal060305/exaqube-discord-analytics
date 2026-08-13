# Exaqube Discord Analytics

PostgreSQL-backed Discord analytics with a FastAPI/SSE API, React client, safe SQL agent, real XLSX/PPTX exports, and a dashboard of rerunnable chart specifications.

## Submission plan

Estimated hours: **[FILL IN]**  
Target submission day: **[FILL IN]**  
Actual time: tracked by implementer; this repository does not fabricate timing or benchmark results.

## Run

1. `Copy-Item .env.example .env`
2. `docker compose up --build`
3. In another terminal run `docker compose run --rm backend python -m backend.db.migrate`. For fixture verification run `docker compose run --rm -e DATASET_PATH=/data/source/test_dataset.csv backend python -m backend.scripts.load_data`.
4. Open http://localhost:5173. The Kaggle loader remains reproducible with `KAGGLE_API_TOKEN` in local `.env`; see Dataset availability below.

## Architecture

```mermaid
flowchart LR
  UI[React client] -->|SSE / REST| API[FastAPI]
  API --> Agent
  Agent --> Registry[Dynamic plugin registry]
  Registry --> Q[query]
  Registry --> C[chart]
  Registry --> X[excel]
  Registry --> P[powerpoint]
  Q --> RO[(Postgres read-only role)]
  X --> Store[Artifact storage]
  P --> Store
  API --> Store
```

Routes are deliberately thin; the agent, SQL validator/executor, plugins, and database layer are separate. The frontend uses real SSE stages, not simulated progress.

## Plugin architecture (primary design)

The registry recursively scans `backend.plugins` for a `plugin.py` module exporting `PLUGIN`, a `Plugin` subclass. Metadata and JSON Schemas are generated at runtime by `Plugin.tool_definition()`; agent core neither imports individual tools nor routes with tool-specific branches. Plugins receive a `PluginContext`, validate Pydantic arguments, yield operational progress, and finish with a structured `PluginResult`. Chaining passes `result_set` data from query to downstream plugins.

### Add a fifth plugin

Create `backend/plugins/markdown_export/plugin.py`:

```python
from pydantic import BaseModel
from backend.plugins.base import Plugin, PluginContext, PluginResult
class Input(BaseModel): text: str
class MarkdownExport(Plugin):
    name = "markdown_export"; description = "Exports markdown"; input_model = Input
    async def execute(self, context, arguments):
        yield {"result": PluginResult(ok=True, data={"markdown": arguments.text})}
PLUGIN = MarkdownExport
```

Restart the backend. `GET /api/plugins` will list it and the agent receives its schema automatically. No core, router, prompt, or registration edit is required. The provider must of course be capable of choosing its advertised tool; the default local heuristic provider is intentionally limited to the supplied four plugins.

## Data model

`messages` is one Discord message/event at `created_at`; times are parsed and stored as UTC `timestamptz`. Servers, channels, and members are normalized. Message source ID is unique, making the loader idempotent. The loader skips invalid timestamps and uses stable `unknown` fallbacks for missing entity fields. Indexed timestamp and foreign-key columns optimize the expected time-bucketed activity queries.

## Security

The agent uses `analytics_reader`, granted only `SELECT` on analytics tables. The application role is separate. SQL is parsed by sqlglot into an AST: exactly one SELECT-family statement is accepted; write/DDL/transaction/COPY expressions and SELECT INTO are rejected. The executor sets a statement timeout and parser-enforced row cap. Artifact plugins bound workbook rows/sheets and deck slides, sanitize filenames with Pydantic patterns, and serve only database-recorded storage keys. Database values are untrusted data; plugins never interpret result content as instructions. Remaining gap: an external LLM can still produce semantically expensive but legal joins; production should add cost estimation and query cancellation telemetry.

## Streaming and artifacts

`POST /api/chat/stream` sends actual SSE events (`agent_started`, `tool_selected`, `tool_progress`, `tool_completed`, `final_response`) and stops producing when the client disconnects. Artifacts are UUID storage objects persisted with content type, size and expiration. `GET /api/artifacts/{id}` cannot access arbitrary paths. A production deployment should schedule deletion of expired records/files; this lean submission has lifecycle metadata but no background reaper.

## Dashboard

Charts are portable structured specs rather than PNGs, so pinning persists title, SQL, spec, and order in PostgreSQL. APIs support pin, unpin, reorder; a rerun can safely re-execute the retained SQL through the same validator.

## Environment

See `.env.example`. `DATABASE_URL` and `DATABASE_READONLY_URL` are required. For a production OpenAI-compatible provider, set `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL`, and `LLM_BASE_URL`; the included `heuristic` provider allows a keyless local demo but is deliberately narrow.

## Verification status

**PASS (local Docker verification, 2026-08-13):** `docker compose config`; backend and frontend image builds; PostgreSQL health; migration; `/api/health`; automatic discovery of five plugins; **19 pytest checks** against Docker PostgreSQL; AST SQL rejection cases including common aggregate/time-filtered reads; read-only-role `INSERT` denial; two loader runs against `data/test_dataset.csv` (message count remained `2`); end-to-end SSE `query -> chart -> powerpoint`; real XLSX inspection (one sheet, two rows, bold headers); real PPTX inspection (two titled slides); dashboard pin/reorder/unpin. A live Groq request successfully executed `SELECT COUNT(*) FROM messages`, returning `2` through the SSE agent path.

**PARTIAL — dataset availability:** the assignment’s official URL is [https://www.kaggle.com/datasets/samyakrajbayar/synthetic-discord-analytics-dataset](https://www.kaggle.com/datasets/samyakrajbayar/synthetic-discord-analytics-dataset). Kaggle currently displays “We can't find that page.” The backend receives `KAGGLE_API_TOKEN` (verified by presence only; no credential was logged), but the supplied dataset remains externally unavailable. The loader has not been removed and retains its official dataset reference. All development, test, and evaluation results below use only the two-row local fixture; no official-dataset results are claimed.

**PARTIAL — provider:** `LLM_PROVIDER=groq` now selects the configurable OpenAI-compatible adapter and was live-verified once against the fixture. The 15-case run showed intermittent `PROVIDER_FAILED` events after initial success, so production retry/rate-limit classification is still needed. The local heuristic provider remains deliberately narrow and should not be judged as analytical-quality routing.

**Evaluation (fixture only):** `python evals/run.py` executed 15 cases with the live application. Routing score: **46.67% (7/15)**. Correctness score: **26.67% (4/15)**. Per-case event/tool selections, latency, failure reason, and unavailable token cost are in `evals/results.fixture.json`. Low results reflect provider failures and the current one-pass planner’s weak multi-tool/decline behavior, not fixture data quality. **Evaluation dataset: local fixture/test dataset; official Kaggle dataset unavailable at supplied URL.**

**NOT EXECUTED:** load testing, client-disconnect cleanup test, browser rendering test, live official-dataset run, and a live provider test covering all 15 cases without provider failures.

## Evaluation, load testing, and deliberate cuts

Deliberate cuts: generated Alembic revisions (the current migration is executable SQLAlchemy metadata); deck charts are prose/table-ready rather than embedded visual charts; no scheduled artifact reaper; no global artifact concurrency semaphore; no structured JSON logging middleware; no CI workflow; and no completed evaluation/load harness. These cuts protect the assessed dynamic-plugin and database-safety core from being replaced by superficial scaffolding.

## Failure modes

SQL validation/query failures yield structured plugin errors; invalid plugin arguments are surfaced safely. Database health is checked by `/api/health`. Exports fail before writing when limits are exceeded. The current demo does not yet distinguish provider timeout/rate limit, cancel thread-based artifact rendering, or enforce a global concurrency semaphore; production should add all three.

## ADRs

See [docs/adr](docs/adr) for plugin discovery, AST SQL safety, SSE, and artifact lifecycle decisions.
