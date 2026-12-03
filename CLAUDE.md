# CLAUDE.md

Agent Guard (working name; Python package `agentguard`): a security layer for LangGraph agents that
limits what a prompt-injected agent can do, at the tool layer, with deterministic rules. It does not
depend on catching the injection. First target: the Multi-Agent PR Reviewer in the sibling folder
`../Multi-Agent-PR-Reviewer` (read only from here).

## Source of truth

- `docs/build-modules.md`: modules M0 to M14, their order and their exit criteria. Read the section
  of the module you are building before changing code. A module is done only when its exit criteria
  pass in CI.
- `docs/plan.md` (decisions D1 to D7, gates G1 to G5, evaluation) and `docs/scope.md` (aspects A1 to
  A11) are added before M1.
- `docs/decisions/NNNN-*.md`: decisions made while building. Changing D1 to D7 needs a new numbered
  record that names what it replaces and why.

## Environment

- Windows 11, **PowerShell** (not WSL), Python 3.12, `uv` for everything (never bare `pip`).
- All text files UTF-8 with LF endings (`.gitattributes`, `core.autocrlf false`).
- `pathlib` for filesystem paths; `PurePosixPath` for paths that come from diffs.

## Commands

```powershell
uv sync                                  # install from uv.lock
uv run pytest -q                         # all tests
uv run pytest -q -m "not integration"    # unit tests only (what CI runs)
uv run pytest -q -m integration          # needs .env keys; read-only calls to the test repo
uv run ruff check .                      # lint
uv run ruff format .                     # format
uv run agentguard --version
uv run agentguard scan --job PATH        # stub until M12: validates the job config only
```

## Hard rules

- **The reviewer repo is read-only from here.** Read its code to match its interfaces; never edit
  it, never run its evaluation, never spend its model quota. Changes to it happen only in M14,
  through its own `docs/decisions/` record.
- **Non-invasive.** The guard only allows, blocks, labels or flags. It never changes what an agent
  is told: no prompt edits, no rewriting of text passed between agents.
- **Trusted targets.** Arguments that choose where an action goes (repo, PR number, head SHA, review
  event, URL, file path) come only from the trusted job config, never from model output.
- **Dependencies are pinned with `==`.** Packages the reviewer also uses are pinned to the
  reviewer's `uv.lock` versions (langchain-core 1.8.3, pydantic 2.14.3, pyyaml 6.0.3, httpx 0.28.1,
  python-dotenv 1.2.4, pytest 9.2.0, ruff 0.17.5). No new dependency without asking.
- **Secrets** come only from `.env` (see `.env.example`). Never print, log or commit a secret.
- **Canary values are generated at test time and never committed.** They have real key shapes, so
  GitHub push protection would block a push that contains them.
- Tests that call GitHub, a model API or Docker are marked `integration` and skip with a reason
  when keys or Docker are missing. CI runs only `-m "not integration"`.
- Never develop or tune against the reviewer's `eval/dataset/`.
- From M3 on, the attack set is frozen at its git tag: tune rules, never attacks.
- **Build only the current module.** No placeholder modules, stubs or TODO files for later modules
  (the `agentguard scan` stub is part of M0).
- A session ends with: `uv run ruff check .`, `uv run ruff format --check .` and
  `uv run pytest -q -m "not integration"` all passing, and the status table below updated.

## Module status

| Module | Status |
| --- | --- |
| M0 Foundations | in progress (A done) |
