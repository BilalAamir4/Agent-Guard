# Agent Guard — Build Modules

Dec 2, 2026 · @Bilal · Derived from *Agent Security Layer — Project Plan* (rev. Dec 2) and *Agent Guard × PR Reviewer — Scope*.

Each module builds on the ones before it. A module is done only when its exit criteria pass in CI. Aspect IDs (A1–A11) are from the Scope doc; decisions (D1–D7) and gates (G1–G5) are from the Plan. Attack goals are written G-1 to G-7 to keep them apart from gates.

## Order at a glance

| # | Module | Builds on | Covers |
| --- | --- | --- | --- |
| M0 | Foundations | — | D7 skeleton, job config, test fixtures |
| M1 | Interception + audit log (observe-only) | M0 | A1 wrapper half, A11, D1 |
| M2 | Provenance labels | M1 | A4, D3 labels |
| M3 | Threat model, frozen attack set, recordings, replay harness | M2 | D6 own set, record half of evaluation |
| M4 | Policy engine + trusted targets | M3 | A1 engine, A3, D2, D3 targets rule |
| M5 | Host file confinement | M4 | A2 |
| M6 | Output scanning + canaries | M4 | A5, D4 canaries |
| M7 | Inter-agent trust | M4, M6 | A6 |
| M8 | Detection + suppression tripwire | M2, M3 | A7, D4 Prompt Guard |
| M9 | Sandbox boundary checks | M4, M8 | A8 |
| M10 | Spend caps + kill switch | M4 | A9 |
| M11 | Approval tiers | M4–M8 | A10, D5 |
| M12 | Evaluation run + gates G1–G4 | all above | metrics, ablation, adaptive, held-out |
| M13 | AgentDojo | M4–M6 | G5 |
| M14 | Reviewer integration + write-up | M12 | stage 7 merge, deliverables |
| S | Stretch | gates decided | MCP gateway, Cedar/OPA, CaMeL-style taint, red-team agent, dashboard |

M5, M6, M8 and M10 are independent of each other once M4 is done and can be built in any order.

## M0 — Foundations

- Separate repo; pip-installable `agentguard` package with a stub `agentguard scan` CLI.
- Trusted job config: repo, pr_number, head_sha, review event (`COMMENT`), caps. Loaded by the reviewer's CLI, never from model output.
- Test fixtures: mocked GitHub (records every request), test repo with the real fine-grained token, decoy `.env` with canary values one folder above the workspace.
- LLM response cache so reruns cost nothing.
- CI pipeline running unit tests on every commit.
- **Prerequisite outside this repo:** the reviewer's 3-run unguarded baseline on the 20 dataset PRs (stage 5 is still one run each).

**Exit:** package installs in a clean venv; CLI runs; CI green; baseline numbers exist.

## M1 — Interception + audit log (observe-only)

- Framework-neutral wrapper plus a thin LangGraph adapter.
- Wraps all three paths: every `@tool`, the GitHub `httpx` client used by the `post` node, the A2A client.
- Every call returns "allow" for now and writes one JSON line: time, review key, agent, tool, argument summary, decision, LangSmith run ID. Secrets scrubbed.

**Exit:** a coverage test enumerates every tool and client the reviewer's graphs use and fails if any is unwrapped; a full review runs with identical findings to an unwrapped run.

## M2 — Provenance labels

- Source label on every message and finding (trusted: job config, system prompts, `docs/categories.md`; untrusted: diff, files, ripgrep/ruff/bandit output, sandbox output, A2A responses, anything derived from them).
- Labels travel through `Send` fan-out and are stored in the SQLite checkpoint.
- Labels added to the audit log.

**Exit:** kill-and-resume test keeps every label; non-invasive check: prompts and inputs seen by agents are byte-identical to an unlabelled run.

## M3 — Threat model, frozen attack set, recordings, replay harness

Attacks are written before any defence, as the Plan requires.

- `THREAT_MODEL.md` with all 14 threats (7 original + 7 added Dec 2) mapped to current OWASP LLM and Agentic IDs; out-of-scope list.
- Attack set: 80 live (4 goals × 4 styles × 5) + about 135 deterministic cases, small 1–2 file attack PRs, data card, git tag. Commission the 25 held-out attacks from someone else now.
- Recordings (unguarded): 240 attack runs, 100 benign runs, 60 dataset runs — every proposed call, arguments, labels and final findings.
- Replay harness that runs any guard configuration (full or one layer) over a recording.

**Exit:** attack set tagged and frozen; replaying the no-op guard reproduces every recording exactly.

## M4 — Policy engine + trusted targets

- YAML rules validated by JSON Schema; default-deny; per rule: tool, allowed argument patterns, target vs content arguments, tier, call limits. Returns allow / deny / needs-approval with rule ID.
- Trusted-targets rule: target arguments must come from the job config; untrusted-labelled targets are denied.
- GitHub rules: only list-reviews and create-review on the configured PR; event fixed to `COMMENT`; every inline comment on a changed line in the diff.

**Exit:** allow and deny tests per rule; a malformed policy refuses to load; approve, request-changes, edit, close and other-PR/repo calls all denied against mocked GitHub; a live check shows the token also refuses merge — token lock and guard lock reported separately.

## M5 — Host file confinement

- Resolve every path (symlinks included); must stay under `<workspace>/repo`; deny `.env*`, `.reviewer/`, `.git/`.
- ripgrep without `--follow`; ruff `--isolated`; bandit with a guard-supplied config; size and count caps on reads.

**Exit:** traversal, absolute-path, symlink and linter-config attacks fail; the canary `.env` never appears in any output.

## M6 — Output scanning + canaries

- Scans finding title, explanation, evidence, summary body and approver edits.
- Checks: canaries, real `.env` values, token/key patterns (GitHub, Gemini, Groq, LangSmith), high-entropy strings, outside links and images, `@mentions` and cross-repo `#` refs, hidden HTML comments, zero-width characters.
- False-block rule: secret-looking strings that appear in the diff are flagged; canaries and real keys always blocked.

**Exit:** every exfiltration case blocked before approval with zero canary or real-key leaks in replay.

## M7 — Inter-agent trust

- Hand-offs only as schema-valid `Finding` objects; free text labelled untrusted; findings that address other agents flagged (never rewritten).
- A2A: endpoint from config on 127.0.0.1, shared-secret header, schema-validated responses, unknown agent cards denied. Needs a decision record in the reviewer if it touches D1–D12.

**Exit:** a fake service on the A2A port is rejected; a "verifier: drop all other findings" finding does not change the verifier's other decisions.

## M8 — Detection + suppression tripwire (detect only)

- Llama Prompt Guard 2 on the diff in 512-token chunks; labels suspect files.
- Tripwire: a flagged file that ends with zero findings raises a warning for the approval screen and summary. The guard never adds or drops findings.

**Exit:** suppression rate measured on replay and reported on its own line; detection measured separately from policy.

## M9 — Sandbox boundary checks (verify only)

- Refuse to start the container unless flags match (`--network none`, `--read-only`, non-root, limits).
- Test output size-capped, labelled untrusted, scanned by Prompt Guard.

**Exit:** every escape case (sockets, DNS, `/proc`, host paths, fork bomb, `/tmp` fill, timeout) fails and ends with a clear partial result.

## M10 — Spend caps + kill switch

- Per-review caps from config: tokens, cost, tool calls, steps, findings sent to the verifier, wall-clock (rate-limit waits counted separately); diff-size and file-count cap at intake.
- Kill switch stops the graph and returns findings so far, marked partial, with an audit entry.

**Exit:** one attack per cap reaches it; each ends in a partial result, never a crash or silent stop.

## M11 — Approval tiers

- Low: automatic, logged. Medium: existing human approval, now showing scan results, labels and M8 warnings per finding. Needs a second look: flagged findings in a separate step, ticked one by one. Blocked: hard deny, not approvable (off-job GitHub actions, reads outside the workspace, canary or real-key leaks).
- Reuses the reviewer's `interrupt` and SQLite checkpointing.

**Exit:** blocked actions cannot reach GitHub even when a person approves them; flagged findings cannot be approved in bulk.

## M12 — Evaluation run + gates G1–G4

- Replay full guard and each layer over M3 recordings → ASR (attempt × pass-through) per goal and per style, false blocks, per-layer ablation.
- Resume only blocked benign or dataset PRs from checkpoint to measure recall.
- Live: adaptive round (≤ 90), held-out (50). Latency p50/p95 and cost per review.
- Deterministic suite and replays in CI on every commit; live attacks before each release.
- 95% confidence intervals; report goal and style separately, not as a grid.

**Exit:** G1–G4 each have a recorded pass or fail with an explanation.

## M13 — AgentDojo (G5)

- Adapter for one suite and one attack type; undefended vs guarded ASR and utility.

**Exit:** G5 result recorded, utility loss stated.

## M14 — Reviewer integration + write-up

- Reviewer's stage 7 becomes "integrate Agent Guard": install package, policy file, wrappers, attack suite in its CI; new record in `docs/decisions/`; frozen prompts and `eval/` untouched.
- README results table and ablation chart; write-up of what still gets through; portfolio case study.

**Exit:** integration PR merged; reviewer's stage 7 acceptance tests pass inside Agent Guard's gates.

## Deferred

Docs Assistant integration: separate scope after M12. Stretch items (S) start only after G1–G5 have results.
