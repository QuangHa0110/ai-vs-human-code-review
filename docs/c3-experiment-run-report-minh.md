# C3 Experiment Run Report — Minh

## Handoff status

- Branch: `feat/c3-pipeline-minh`
- Experiment source commit: `16ac137e5c552978c436d14e476c637c68b0f98c`
- Frozen input SHA-256: `fabd9aa77b41ef3214edf5718f3b02c87540ea83ae7c6976605c05039f153fe6`
- Seed: `20261121`
- Claude model: `claude-sonnet-5-5`
- GPT model: `gpt-6.2-sol`
- Claude Code: `2.1.334 (Claude Code)`
- Codex CLI: `0.166.0`
- Remaining run errors: none

This report describes one participant run. Other participants run the same matrix independently; the research lead combines the separate handoff packages.

## Completed workload

| Artifact | Valid | Expected |
|---|---:|---:|
| D3 reviews | 15 | 15 |
| D1 reviews | 200 | 200 |
| D2 reviews | 224 | 224 |
| All reviews | 439 | 439 |
| Claude primary judgments | 439 | 439 |
| GPT secondary judgments | 32 | 32 |

The secondary sample contains 5 PRs per reviewer for D1 and 11 PRs per reviewer for D2. No review or judgment was skipped because of a run or parse error.

## Verification

- Full test suite: `332 passed, 1 skipped`.
- `c3 analyze` completed and produced all expected RQ tables and the recall plot.
- All nine review groups have the expected `n_valid_judgment` count, totaling 439.
- The handoff ZIP passed CRC validation and contains no `.env`, credentials, or `results/review-cache/` entries.

## Headline results from this participant run

| Dataset | Reviewer | Mode | Recall | Mismatch rate |
|---|---|---|---:|---:|
| D1 | Claude | diff | 0.3750 | 0.5403 |
| D1 | Claude | agent | 0.3750 | 0.5278 |
| D1 | GPT | diff | 0.2083 | 0.6216 |
| D1 | GPT | agent | 0.1667 | 0.6667 |
| D2 | Claude | diff | 0.1119 | 0.7714 |
| D2 | Claude | agent | 0.1399 | 0.7313 |
| D2 | GPT | diff | 0.1259 | 0.7595 |
| D2 | GPT | agent | 0.1469 | 0.8165 |

For the primary RQ3 comparisons, the Holm adjustment across D1/D2 × diff/agent produced:

| Comparison | Raw p | Holm-adjusted p |
|---|---:|---:|
| D1 / agent | 0.012999 | 0.051995 |
| D1 / diff | 0.046195 | 0.138586 |
| D2 / agent | 0.973503 | 1.000000 |
| D2 / diff | 0.603940 | 1.000000 |

These values are outputs of this participant run and should not be treated as the final cross-participant conclusion before the lead completes aggregation.

## Files for the research lead

Send the following binary package outside Git, through the internal handoff channel:

- `c3-participant-run-20261203.zip`
- ZIP SHA-256: `e895828b0d70b411a639e73e0def39617a81cde2aa50c6d9e84a43e9b5feb92d`
- ZIP size: approximately 12 MB

The ZIP contains:

- `data/reviews/` — all 439 review artifacts;
- `data/judgments/` — all primary and secondary judgment artifacts and manifests;
- `results/rq1_rq2.csv`;
- `results/rq3_pairwise.csv`;
- `results/rq3_variability.csv`;
- `results/rq4_by_category.csv`;
- `results/rq5_pooled.csv`;
- `results/rq6_context.csv`;
- `results/judge_agreement.csv` and the remaining supporting result tables;
- `results/rq1_recall.png`;
- `results/run-metadata.md`.

The ZIP intentionally excludes `.env`, credentials, local Git caches, and `results/review-cache/`.
