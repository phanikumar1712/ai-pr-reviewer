# Evaluating pull request reviews

Run these commands from `backend/` with Python 3.12. Validation, the rule baseline and replay use only the standard library.

```bash
python -m evaluation validate
python -m unittest discover -s tests -p 'test_evaluation*.py'
python -m evaluation baseline --split all --out evaluation/runs/reference
```

Open `evaluation/runs/reference/report.html` locally. Filter by missed, extra, mismatched or failed reviews and search for a file or case ID. Expand a case to inspect the diff and findings. The same directory contains a Markdown summary, a JSON report with evidence and a JSONL prediction file. Outputs are ignored by Git. Use an empty directory or omit `--out` for a timestamped directory.

## Dataset v1.0

The [six fixture files](../backend/evaluation/golden/) contain 28 synthetic Python and JavaScript changes. Each family compares one original snippet with two variants, one introducing defects and one corrected control. Three families have multiple findings. Paired variants stay in the same split.

| Split | Cases | Clean controls | Expected findings |
| --- | ---: | ---: | ---: |
| dev | 32 | 16 | 17 |
| test | 24 | 12 | 14 |
| all | 56 | 28 | 31 |

Use the default dev split for iteration and reserve test for comparisons after tuning. Both splits are public. These small examples assume surrounding imports and dependencies exist. Labels express the intended review of the changed lines. They have no independent human adjudication. A plausible additional finding can score as a false positive. Inspect disagreements before drawing conclusions about real projects.

The rule baseline is a smoke test built alongside these fixtures. On all 56 cases it matched 9 of 31 findings, missed 22 and produced zero extras. Precision was 100%, recall 29.0% and micro F1 45.0%. These numbers describe the [offline rules](../backend/evaluation/baseline.py) only. AI performance needs separate predictions.

## Replay and compare

```bash
python -m evaluation score --split all \
  --predictions evaluation/runs/reference/predictions.jsonl \
  --compare evaluation/runs/reference/report.json --max-f1-drop 0
```

That round trip should yield zero score changes. Substitute another predictions file to evaluate a candidate. The scorer requires one JSON object per selected case on separate lines in any order. Missing, duplicate and unknown IDs fail validation. An empty issues array means the reviewer returned no findings. Record failures explicitly.

```jsonl
{"case_id":"session-log-bug","issues":[{"file":"src/session.py","category":"SECURITY","severity":"HIGH","issue":"A session token is logged","suggestion":"Log only the event","code_snippet":"logger.info(session_token)"}],"elapsed_ms":230}
{"case_id":"session-log-fix","issues":[],"failed_agents":[]}
```

For just these two rows, use `python -m evaluation score --case session-log-bug --case session-log-fix --predictions sample.jsonl`. The snippet fields, elapsed milliseconds and failed agent names are optional. External integrations should send only the diff to reviewers. IDs reveal the expected variant.

## Evaluate the AI specialists

Install the backend dependencies and configure `OPENROUTER_API_KEY` as described in the [README](../README.md). Live mode sends synthetic diffs to OpenRouter and may incur charges. Start with a single case.

```bash
python -m evaluation live --case session-log-bug --timeout 90
```

Each case invokes the five production specialists concurrently, with a separate timeout in seconds per specialist. Cases run sequentially. The full set makes 280 specialist invocations before provider retries. Choose an approved model with `--model` or use the server default. The report records the model, prompt fingerprint and timeout. Repeat model runs to assess variability.

The runner bypasses GitHub, repository preferences, static analysis, history, deduplication and summary generation. Successful responses survive partial failures. Each finished case is flushed to disk. A score replay reads its original JSONL in place.

## Reading scores

- A prediction must match the file and category and contain at least one alternative from **each** term group in the issue description. Matching uses case-insensitive substrings. It can miss paraphrases and accept misleading wording. Suggestions are recorded without judging their correctness.
- One-to-one matching maximizes the number of detections. It prefers matching lines and severity when choosing candidates. Duplicates count as extras. Unmatched labels count as misses.
- Precision is matched findings divided by all predictions. Recall is matched findings divided by expected findings. Micro F1 is twice the matches divided by the sum of predicted and expected counts. Macro F1 averages F1 across categories with expected findings. Undefined ratios appear as null or a dash.
- High-priority recall covers HIGH and CRITICAL labels. Line accuracy uses the application's diff anchor and severity accuracy uses exact labels, both over matched findings. Missing anchors count as incorrect. The JSON includes a severity confusion matrix.
- Exact detection requires a completed case with zero misses and extras. Line and severity are graded separately. Clean false alarm rate counts clean cases with any predictions. Clean pass rate requires a completed review with zero predictions. Incomplete runs fail the evaluation even when some detections succeed.
- Mean and nearest-rank p95 latency use cases with timing data. Compare runs with identical case fingerprints and scoring versions. Deltas are current minus previous, with improved and regressed cases based on exact detection.

Use `--min-f1`, `--max-false-alarm` and `--max-f1-drop` with fractions from 0 to 1. A drop of 0.02 means two percentage points. The last flag requires `--compare`. Exit code 0 means success, 1 means a reviewer failed or a limit failed (including an undefined required score), and 2 indicates invalid input or configuration.

## Adding cases

Copy an existing family, give it a unique ID and keep both variants together. Write the exact new evidence line including indentation, rationale, severity and alternatives for each required concept. Check the control for unrelated issues. Update the version, coverage assertions and documented counts when changing the dataset. Run validation and the tests above. The offline GitHub Actions job runs the same checks and prints the dev baseline. The full backend test suite also exercises all five real prompt templates with a simulated provider.
