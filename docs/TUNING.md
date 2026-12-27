# Tuning redactd without an LLM

`bench/autotune.py` is a tuning loop that runs on its own. It needs no LLM, no cloud service and no paid compute. It
generates new synthetic test documents, runs the models over them once, searches for better score thresholds, and
then checks the result on documents the search never saw. Everything runs on your own CPU. The only network
traffic is the one-off model download.

## Run it

```bash
bash scripts/tune_home.sh
```

On the first run this sets up a small Python environment (`.venv`) and fetches the models. You need `HF_TOKEN` set
once for the private redactd-small model. It then runs `python bench/autotune.py all`. When it finishes, read
`bench/out/tune/REPORT.md`.

| Step | What it does | Time on 4 cores |
|---|---|---|
| gen | about 6,000 new synthetic documents (5 packs × 600 × 2 splits), each one validated | seconds |
| cache | runs redactd-small and GLiNER once per document; resumable | about an hour on the first run, then only new documents |
| search | tries score thresholds per model and entity type, scoring only the documents a change touches | minutes |
| confirm | shipped vs proposed values on the confirm split and the regression suites, with the leak check | about a minute |

More documents give steadier numbers. `bash scripts/tune_home.sh --scale 10` gives 2,000 documents per pack per
split. Raising the scale keeps the documents already cached and only adds new ones.

## Read the verdict

* **ACCEPT**: on documents the search never saw, no set lost more than 0.1 pt of direct recall or 0.25 pt of
  indirect recall, no extra direct value was left visible after redaction, and precision or recall improved by a
  margin that matters. Apply it:
  ```bash
  python bench/autotune.py apply
  ```
  ```bash
  python -m pytest -q tests
  ```
  ```bash
  python bench/gate.py
  ```
  `apply` writes `THRESHOLDS` and `SOLO_THRESHOLDS` into `redactd/lexicon.py` and re-exports
  `apps/web/lib/rules.generated.json`, so the browser and the server stay in step. Commit the change on a branch
  and open a PR. CI runs the gate on its own runners, and the blind held-out evaluation still decides whether the
  change ships.
* **REJECT** or **NO CHANGE**: nothing to do. The report says why.

## Improve the rules by hand, and measure it

Rule changes don't need re-caching, because rules re-run every time documents are scored. After editing
`redactd/rules.py`, `redactd/post.py` or the lexicon, run:

```bash
python bench/autotune.py score
```

This prints recall, precision and "direct in output" for every tune and confirm set. It also shows the change since
the last run, and appends a line to `bench/out/tune/history.jsonl`, so you can see whether each edit helped. To find
what to fix, list the most common misses and false positives on the tune split:

```bash
python bench/autotune.py misses tune_work_hard
```

It only reads tune sets, so the confirm split stays a fair check.

If you change a rule, also update `apps/web/lib/redact.ts` where needed and re-export the rules
(`python -m redactd.rules --export`). `tests/test_rule_parity.py` checks that Python and TypeScript agree.

## Run it on a schedule

On macOS or Linux, run it every night at 02:17 with cron (`crontab -e`):

```
17 2 * * * cd /path/to/redactd && bash scripts/tune_home.sh >> bench/out/tune/cron.log 2>&1
```

On a Mac, the computer has to be awake at that time. Under System Settings → Battery → Options, allow it to wake for
network access, or pick an hour when it is usually on. Each run writes a new `REPORT.md`, and nothing is applied
until you run `apply`.

## Rules the loop keeps

* It never reads held-out sets. `autotune.py` refuses any set whose role in `bench/report.py` is `held-out`.
* It prints and stores counts only, never document text. The generated documents are synthetic, from the dev value
  pools only.
* Recall comes first. A threshold may rise only while every set keeps its tier recall within budget and every
  entity type keeps at least 99% of its starting recall.
* Its numbers are optimistic. The generated packs share templates with the committed dev sets, so treat the report
  as a filter. The CI gate and the held-out evaluation are the judges.

## What it cannot do

It tunes thresholds and measures rules. It does not change model weights. Retraining redactd-small on more
finance and work data is the next large step, and it needs a GPU (`scripts/train_distilled.sh`). The generators in
`data/tools/` are where new document types, formats and traps get added. Each one you add makes the loop's test
data harder.
