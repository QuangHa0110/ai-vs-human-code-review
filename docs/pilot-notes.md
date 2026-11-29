# Pilot notes (D2 pilot, 2026-11-30)

The pilot was 8 D2 PRs, two per repo (apache/flink, apache/iceberg, apache/kafka, trinodb/trino), created 2026-07-01..07-31. That window does not overlap the main D2 window (2026-08-01..11-20). There are 18 valid human references after classification.

## Results per arm (run 1)

| Reviewer | Mode | Reviews | Run errors | Parse errors | Tool rejections | AI comments | Refs matched (of 18) | Wall time (8 PRs) |
|---|---|---|---|---|---|---|---|---|
| Claude Sonnet 5.5 | diff | 8 | 0 | 0 | 0 | 22 | 3 | 295 s |
| Claude Sonnet 5.5 | agent | 8 | 0 | 0 | 0 | 22 | 4 | 696 s |
| GPT gpt-6.2-sol (Codex CLI) | diff | 8 | 0 | 0 | 0 | 15 | 0 | 120 s |
| GPT gpt-6.2-sol (Codex CLI) | agent | 8 | 0 | 0 | 0 | 12 | 0 | 377 s |

Primary judge: Claude. Claude agent made 34 read-only tool calls (Read/Glob/Grep) in total. Every call stayed inside the snapshot.

## Problems found and fixed during the pilot

1. **Anonymization damaged the reference text.** Java annotations (`@Nullable`, `@Override`), Javadoc tags (`@param`), `@interface` and Python decorators (`@torch.no_grad()`) were treated as GitHub logins. Every bare occurrence of the word was then replaced as well, so "nullable" became `reviewer_xxxxxxxx`.
   - Fix: none of these are harvested as mentions any more, and bare words are replaced only for real reviewer and author logins.
   - D1, D3, the D2 pilot and main D2 were all reloaded with the fixed code. The old data was set aside, not used.
2. **Claude agent mode: 6 of 8 runs rejected as `outside_snapshot`.**
   - Cause: the model guessed absolute paths (`/workspace/...`, `/repo/...`, `/`).
   - Fix: the agent prompt now says the repo is the working directory and to use only relative paths. After the fix there were 0 rejections.
   - The rejection log now records which tool call was rejected.
3. **The judge and classify wrote reasoning before the JSON, and the review sometimes wrapped JSON in a ```json block.**
   - Fix: the parser accepts a JSON array (bare or fenced) that closes the output, and the judge and classify prompts add "Output only the JSON array, with no explanation".
   - JSON buried in the middle of prose still fails loudly.
4. **The judge could not resume after an interruption.**
   - Cause: the fingerprint recorded `tool_version=None` until the first call.
   - Fix: the CLI version is now probed as soon as the runner is created.
5. **The Claude judge occasionally returns "judge runner failed".** Re-running the command resumes where it stopped, so the main-run scripts retry up to 3 times.

## Manual reading of judgments (5 PRs)

- `flink#28733`: Claude AI1 (NaN/Infinity throwing NumberFormatException) matches the reviewer's question about `Double.NaN`/`Infinity` → **correct**. GPT's comments cover timestamp precision, float→decimal and allowlist duplication; the references are about the error message, nullability and NaN → **correctly no match**.
- `kafka#23004`: the references are about the shutdown race and unchecked return values. GPT AI1 (a shutdown ordering race) is close in topic but not the same concern; Claude's comments are about style (imports) → **no match is correct**. GPT AI1 is a borderline case and should be noted for the annotators.
- `trino#30130`: the references ask for tests covering the BigDecimal branch. GPT talks about the JMH benchmark; Claude says the BigDecimal fallback is dead code, which is related but a different concern → **no match**, acceptable.
- Conclusion: the judge does not over-match. GPT's 0/18 in the pilot reflects a small sample in which GPT comments on different issues than humans do, not a judge error. The judge's precision will be checked against human labels on the annotation set.

## Power analysis

- **Pilot inputs.**
  - Discordant pairs between Claude and GPT (diff): p = 3/18 ≈ 0.167.
  - 2.25 refs/PR.
  - Design effect assumed to be 1.5, since the pilot is too small to estimate the ICC.
- **Required sample size.** With α = 0.05/3 (Bonferroni) and 80% power, `c3 power` gives (`results/power.json`):
  - Δ = 0.10 needs 173 refs / 116 PRs.
  - Δ = 0.12 needs 119 refs / 70 PRs (at 2.55 refs/PR).
  - Δ = 0.15 needs 75 refs / 45 PRs.
- **Actual main D2:** 56 PRs / 143 valid references (2.55 refs/PR). The smallest detectable difference is about **Δ ≈ 0.13**. A smaller difference cannot be concluded from D2 alone; the report must say so.

## Prompt freeze

After the fixes above, the prompts in `src/c3/review.py`, `src/c3/judge.py` and `src/c3/classify.py` were frozen at tag `prompt-freeze-1205`. The main run uses only this tag.

## Main run (2026-11-29..30)

- **Reviews:** every configuration finished with 0 run errors and 0 parse errors in the final artifacts.
  - D1 Claude diff had 1 rejected attempt and D1 Claude agent had 2 (tool calls `Write` and a non-read tool). A rerun of the same command succeeded.
  - Claude agent made 75 read-only tool calls on D1 and 256 on D2, all inside the snapshot.
- **Judging:** the Claude judge returned "judge runner failed" three times in a row on D1 GPT diff. The catch-up script resumed it. After that the judge prompt was tightened (verbatim straight-quoted `ref_id`) and `judge_pr` retries up to 3 times. **The judge prompt therefore differs from the one used in the pilot**; the reviewer prompt did not change. Tag `prompt-freeze-1205` points at the judge-retry commit.
- **Codex event log.** Codex CLI 0.172 `--json` printed only `agent_message` items, never `command_execution`, even in agent mode. Yet GPT agent used a median of 86,368 input tokens against 21,603 in diff-only (more than 2× in 40 of 56 D2 PRs), so it did read files without logging them.
  - The outside-snapshot check cannot be verified for GPT agent from the log. The working directory is the snapshot itself, so a read outside it is unlikely.
  - GPT diff-only ran in an empty temporary directory. Its input tokens minus diff characters/3.6 stay between 13.4k and 17.7k across PRs, which is consistent with no file reads.
- **Run variability:** GPT runs 2–3 are real reruns, not cache copies (started 1.5 h later, different raw output on all 25 D1 PRs), even though GPT's recall did not change across runs.
