"""Cache the live Standard pipeline's MODEL findings (no rules) for the H13 dev sets: bench/out/raw_h13_<set>.jsonl
(gitignored). Rules and finalize are re-run per arm by research/h13/run_h13.py, so the arms differ only in code under test.

    python research/h13/cache_models.py [sets...]
"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "research/h1"))
SETS = ["dev_work_hard", "dev_finance_hard", "dev_work", "dev_finance_v2", "eval_gretel_fin", "eval_nemotron_fin"]
_P = None
def _init():
    global _P
    from redactd.pipeline import Pipeline
    _P = Pipeline.from_env(threads=1); _P.warm("standard")
def _run(text):
    raw, _ = _P.detect_raw(text, "standard")
    return [[s.start, s.end, s.type, s.source, s.score, s.label] for s in raw if s.source != "rules"]
if __name__ == "__main__":
    import data as D
    for name in (sys.argv[1:] or SETS):
        rows = D.load_rows(name)
        with ProcessPoolExecutor(4, initializer=_init) as ex: res = list(ex.map(_run, [r["text"] for r in rows], chunksize=4))
        with open(f"{ROOT}/bench/out/raw_h13_{name}.jsonl", "w") as f:
            for r, x in zip(rows, res): f.write(json.dumps({"id": r["id"], "raw": x}) + "\n")
        print(name, len(rows), flush=True)
