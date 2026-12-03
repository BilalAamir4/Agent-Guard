# 0001: M0 Foundations

- Date: 2026-12-04
- Status: accepted

## Session A

- Layout: src layout, package `agentguard`, uv_build backend (same range as the reviewer), Python 3.12 only.
- Dependencies: only `pydantic==2.14.3` and `pyyaml==6.0.3`; dev group pytest 9.2.0 and ruff 0.17.5.
- Job config: frozen, `extra="forbid"` pydantic models `JobConfig` (repo, pr_number, head_sha, event, caps).
- Validation: repo `OWNER/NAME` regex with name not `.`/`..`; pr_number strict int >= 1 (no bool); head_sha 40 lowercase hex; event only `COMMENT`.
- Caps: all optional and unset (None = not enforced) until M10 sets numbers; each must be > 0 and strictly typed (bool and strings rejected, floats allowed only for cost and wall-clock).
- Loading: `.yaml`/`.yml`/`.json` only, UTF-8, every failure becomes `JobConfigError` naming the file and each failing field; no environment variables are read.
- CLI: `agentguard --version`; `agentguard scan --job PATH` validates the config and prints two stub lines (exit 0, or 2 on error); no subcommand prints help and exits 2.
- CI: `test` job on ubuntu and windows (lock check, ruff check, format check, unit tests) plus an `install-check` job that builds the wheel and runs it from a clean venv.
