# tasksforge: scope, stack and TDD plan

A lightweight async job execution engine for Python 3.14. Jobs are durable in PostgreSQL. A broker hands out job ids and workers run registered async handlers.

## Stack

| Concern | Choice |
|---|---|
| Runtime | Python 3.14, pydantic v2 (domain models) |
| Persistence | PostgreSQL, SQLAlchemy 2.x async ORM, asyncpg driver |
| Migrations | Alembic (schema is never created with `create_all` outside tests) |
| Tests | pytest, pytest-asyncio, hypothesis, testcontainers (postgres), time-machine, pytest-cov |
| Quality | ruff, mypy |

## Architecture decisions

- **Domain vs persistence are separate.** `core/` (`Job`, `JobState`, `TaskRegistry`) stays pure pydantic with no SQLAlchemy imports. `storage/` holds the ORM model `JobRow`, a mapper to and from `Job`, and a `JobRepository`.
- **`JobRepository` is a Protocol** with two implementations. `InMemoryJobRepository` is used by fast unit tests. `PostgresJobRepository` is used by integration tests and production. Both must pass the **same contract test suite**.
- **Broker carries only job ids** (current design). Postgres is the source of truth for state.
- **State transitions are enforced twice.** The domain `TRANSITIONS` table is authoritative. The repository uses compare-and-set updates (`UPDATE ... WHERE id=:id AND status=:expected`) so two workers cannot both claim a job.
- **Time is always read via `datetime.now(UTC)`** (not `time.monotonic`), so time-machine can control it.
- **Optional later:** a Postgres-backed broker using `SELECT ... FOR UPDATE SKIP LOCKED`.

## Test layers

| Layer | Dir | Tools | DB |
|---|---|---|---|
| Unit | `tests/unit` | pytest, hypothesis, time-machine | none (in-memory fakes) |
| Integration | `tests/integration` | pytest-asyncio, testcontainers | real Postgres container |
| Reliability | `tests/reliability` | all of the above | real Postgres container |

Markers: `unit`, `integration`, `reliability`. Run `pytest -m unit` for the fast loop and `pytest` for everything.

Test conventions:
- One session-scoped Postgres container. Each test gets a clean schema, either by rolling back a transaction or by truncating tables.
- Hypothesis is used for properties, not just examples:
  - No sequence of transitions ever leaves a terminal state.
  - `Job` to `JobRow` to `Job` round-trips for arbitrary args and kwargs.
  - Every `(old, new)` pair is accepted if and only if it is in `TRANSITIONS`.
  - Retry count never exceeds `max_retries + 1` attempts.
- time-machine is used for `created_at`/`started_at`/`finished_at` ordering, retry backoff, timeouts and visibility timeouts. Caveat: it patches wall-clock time, and asyncio's loop clock uses `time.monotonic`. Test sleeps and timeouts with a short real delay or an injected clock, and verify time-machine's behaviour for your version.
- Coverage gate: `--cov=tasksforge --cov-branch --cov-fail-under=90`. Raise it as modules land.

## Milestones (each is red, green, refactor)

0. **Tooling.** Dependencies, pytest config, coverage, markers, CI-friendly commands.
0b. **Logging.** `tasksforge/logging.py` (context binding, JSON formatter, `configure_logging`), `NullHandler` in `__init__.py`, `caplog` tests.
1. **Domain: `states.py`, `job.py`.** Transition table, `Job.transitions`, timestamps (time-machine), property tests.
2. **Domain: `registry.py`.** Duplicate and unknown names, non-async handler rejection, `resolve_name`.
3. **`InMemoryBroker`.** FIFO, `None` as stop sentinel, `close(consumers)` emits one sentinel per consumer, enqueue after close fails.
4. **Storage contract.** Write `JobRepository` contract tests, then implement `InMemoryJobRepository`.
5. **Postgres storage.** ORM model, Alembic baseline migration, `PostgresJobRepository` passes the same contract in testcontainers. Add concurrency tests: two claimers, one winner.
6. **Executor.** Run a handler, record result or error, retry up to `max_retries`, per-job timeout. Logs started, succeeded, failed, retrying and timed out.
7. **Worker and concurrency limit.** N consumers, semaphore bound, graceful shutdown. Logs worker start and stop, and unexpected errors with tracebacks.
8. **Engine.** `register`, `submit`, `get`, `cancel`, `start`/`stop`, `EngineNotRunningError`, `JobNotFoundError`. Logs start, stop, submit and cancel.
9. **Reliability.** Cancellation while running, crash recovery (jobs stuck in `RUNNING` are re-queued on start), at-least-once semantics, many jobs with many workers.
10. **Docs and examples.**

## Observability and logging

- Library code only uses `logging.getLogger(__name__)`. `tasksforge/__init__.py` attaches a `NullHandler`, so the library is silent until the application opts in.
- Optional `tasksforge.logging.configure_logging(level, json_output=True)` helper for applications.
- JSON formatter emits one line per record, with `job_id`, `task_name`, `attempt`, `duration_ms` and `exception` as fields.
- A `contextvars` variable binds job context (`job_id`, `task_name`) for the duration of a job run, so every log line inside a handler is tagged, even across `await`s and concurrent jobs.
- The domain layer (`core/`) does not log. It raises exceptions, and the engine, worker, executor, broker and repository log.
- Levels: DEBUG = queue operations and payload details; INFO = lifecycle (submitted, started, succeeded); WARNING = retries and cancellation; ERROR = a job failed for good; `log.exception` for unexpected engine or worker errors.
- Messages are constant strings. Variable data goes in `extra={...}`.
- Never log `args`, `kwargs` or `result` at INFO or above, since they may contain secrets or PII.
- Tests use `caplog`: context fields are attached, JSON output parses, failures log at ERROR with `exc_info`, concurrent jobs keep separate `job_id`s, and payloads never appear at INFO.
- Later, optionally: correlation ids passed to `submit()` and OpenTelemetry trace ids in the same context.

## Open decisions

- Handler results and errors are stored as JSONB. Decide the serialization rule for non-JSON results.
- Retry policy: fixed or exponential backoff, and where the scheduled retry time is stored (`run_at` column).
- Whether to ship a Postgres broker, or keep the broker in-process and rely on startup recovery from the DB.
