"""Cache raw Standard-mode findings (rules excluded; distilled model only, floor 0.2) for DEV sets -> bench/out/raw_std_<set>.jsonl.
Same row format as bench/devtools.py cache, but without GLiNER, so it is ~8x faster. Refuses non-dev sets.
    DISTILLED_DIR=browser/models/redactd-small GLINER_DIR=browser/models/gliner OPENMED_DIR="" REDACTD_STANDARD=distilled \
    python research/h1/cache_std.py SET [SET...]
"""
import json, os, sys
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import data as D
_P = None

def _init():
    global _P
    from redactd.pipeline import Pipeline
    _P = Pipeline.from_env(threads=1); _P.warm("standard")

def _raw(row):
    raw, _ = _P.detect_raw(row["text"], "standard", 0.2)
    return {"id": row["id"], "raw": [[s.start, s.end, s.type, s.source, s.score, s.label] for s in raw if s.source != "rules"]}

if __name__ == "__main__":
    with ProcessPoolExecutor(os.cpu_count(), initializer=_init) as ex:
        for n in sys.argv[1:]:
            rows = D.load_rows(n)
            with open(f"{D.ROOT}/bench/out/raw_std_{n}.jsonl", "w") as f:
                for r in ex.map(_raw, rows, chunksize=4): f.write(json.dumps(r) + "\n")
            print("cached", n, flush=True)
