# Requirements matrix

| Requirement | Implementation | Evidence | Status | Notes |
|---|---|---|---|---|
| Docker startup | Compose with Postgres, FastAPI, Vite/Nginx | `docker compose config`, images built, services started | PASS | Backend/frontend service healthchecks remain a future improvement. |
| PostgreSQL foundation | Normalized server/channel/member/message schema | `backend/db/models.py`, live `\dt` | PASS | Executable metadata migration, not Alembic revision. |
| Official Kaggle dataset | Existing KaggleHub loader retains assignment URL | Token presence verified in backend; Kaggle page reports “We can't find that page” | PARTIAL | Official dataset not downloaded or evaluated. |
| Idempotent fixture loader | `ON CONFLICT DO NOTHING` source ID | Fixture load twice: 2 then 2 messages | PASS | Fixture only; not an official-dataset result. |
| Read-only agent DB role | `analytics_reader` grant + separate async engine | Direct INSERT denied by Postgres | PASS | Other writes need a dedicated regression suite. |
| AST SQL safety | sqlglot single-statement SELECT allowlist | 12 SQL discovery/safety tests | PASS | Function deny list is intentionally limited to known dangerous functions. |
| Dynamic plugins | Package scanning `PLUGIN` exports | `/api/plugins` lists five | PASS | Import failures are not isolated. |
| Fifth plugin | `word_summary` independently follows README contract | Automated execution test | PASS | Demonstration plugin retained as evaluator reference. |
| Plugin chaining | Prior output mapping in plugin metadata | Live query->chart->pptx SSE | PASS | Heuristic provider routes a limited grammar only. |
| XLSX/PPTX artifacts | openpyxl / python-pptx + DB artifact record | Both files opened programmatically | PASS | PPTX does not embed chart visuals yet. |
| Dashboard | Postgres chart spec persistence/order endpoints | Pin/reorder/unpin manually exercised | PASS | Rerun UI/API needs explicit endpoint. |
| SSE | Event generator checks disconnect before next event | Live endpoint showed stages | PARTIAL | Disconnect/partial-file cleanup test not executed. |
| Provider abstraction | heuristic + OpenAI-compatible HTTP provider; `groq` selects compatible adapter | Live Groq fixture query returned message count 2 | PARTIAL | Later evaluation calls produced `PROVIDER_FAILED`; retry/rate-limit handling absent. |
| Recovery/retries | Structured errors returned to agent | Validation failures exercised | PARTIAL | Bounded retry policy not implemented. |
| Prompt injection | Provider system instruction + untrusted-data boundary | Fixture contains injection text | PARTIAL | No provider-backed adversarial run. |
| Resource limits/cleanup | rows, sheets, slides and expiry metadata | Code review | PARTIAL | No cleanup worker or concurrent test. |
| Evaluation harness | 15 fixture-only prompts and executable runner | `evals/results.fixture.json`: routing 46.67%, correctness 26.67% | PARTIAL | Provider failures and limited chaining/decline lowered results; not official-data evaluation. |
| Load test | Scenario guidance | `load_tests/README.md` | NOT EXECUTED | No measured numbers. |
| Structured logs/tracing | Trace in SSE agent event | Live stream trace ID | PARTIAL | JSON request/plugin/SQL logging absent. |
| CI | GitHub Actions installs dev dependencies, starts PostgreSQL, migrates, fixture-loads, lints, type-checks and tests | `.github/workflows/ci.yml` | PARTIAL | Configuration added but has not run on GitHub in this workspace. |
