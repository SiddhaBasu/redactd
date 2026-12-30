"""The detection pipeline: rules -> models -> finalize (merge, filters, propagate). Same stages as the browser worker.

    Pipeline.detect(text, mode) -> (list[Span], timings)

mode: 'rules' | 'standard' | 'thorough'. Which models each mode runs is data (MODES below), so swapping the
Standard model for the distilled one is a one-line change. Models load lazily and are shared across requests.
"""
from __future__ import annotations
import os, time
from . import rules
from .domains import extra_labels
from .types import GLINER_LABELS
from .post import Span, Options, finalize, spans_json, trim_bounds  # noqa: F401  (re-exported)

MODEL_NAMES = {"openmed": "OpenMed", "gliner": "GLiNER", "distilled": "redactd-small"}
SECOND_LOOK_MAX = 100_000     # characters; above this the line-by-line second look (models.lines) costs too much
DEFAULT_MODES = {"rules": [], "standard": ["openmed"], "thorough": ["openmed", "gliner"]}

def _modes_from_env():
    """REDACTD_STANDARD / REDACTD_THOROUGH = comma-separated model names override the defaults."""
    m = {k: list(v) for k, v in DEFAULT_MODES.items()}
    for k in ("standard", "thorough"):
        v = os.getenv(f"REDACTD_{k.upper()}")
        if v is not None: m[k] = [x for x in v.split(",") if x]
    return m

class Pipeline:
    def __init__(self, openmed_dir: str | None = None, gliner_dir: str | None = None, threads: int = 0,
                 distilled_dir: str | None = None, modes: dict | None = None):
        self.dirs = {"openmed": openmed_dir, "gliner": gliner_dir, "distilled": distilled_dir}
        self.threads = threads; self.modes = modes or _modes_from_env(); self._models: dict = {}
        # The distilled model replaces OpenMed in Standard wherever its files are deployed (it beats OpenMed on every
        # held-out set, see bench/out/report.md), unless REDACTD_STANDARD says otherwise. Its weights are built by
        # scripts/train_distilled.sh and are not in git, so a checkout without them falls back to OpenMed.
        # Thorough = distilled + GLiNER (higher recall than OpenMed + GLiNER on every held-out tier; owner decision).
        if modes is None and self.has("distilled"):
            if os.getenv("REDACTD_STANDARD") is None: self.modes["standard"] = ["distilled"]
            if os.getenv("REDACTD_THOROUGH") is None: self.modes["thorough"] = ["distilled", "gliner"]

    def has(self, name: str) -> bool:
        d = self.dirs.get(name)
        return bool(d) and os.path.exists(os.path.join(d, "onnx")) and os.path.exists(os.path.join(d, "tokenizer.json"))

    @classmethod
    def from_env(cls, threads: int | None = None):
        root = os.path.join(os.path.dirname(__file__), "..")
        return cls(os.getenv("OPENMED_DIR", os.path.join(root, "browser/models/openmed-small")),
                   os.getenv("GLINER_DIR", os.path.join(root, "browser/models/gliner")),
                   int(os.getenv("MODEL_THREADS", "0")) if threads is None else threads,
                   os.getenv("DISTILLED_DIR", os.path.join(root, "browser/models/redactd-small")))

    def model(self, name: str):
        if name not in self._models:
            from .models import TokenClassifierOnnx, GlinerOnnx
            d = self.dirs[name]
            self._models[name] = GlinerOnnx(d, self.threads) if name == "gliner" else TokenClassifierOnnx(d, self.threads)
        return self._models[name]

    def warm(self, mode: str):
        for n in self.modes[mode]: self.model(n)

    def versions(self) -> dict:
        return {"rules": rules.RULES_VERSION, **{n: os.path.basename(os.path.normpath(self.dirs[n] or "")) for ns in self.modes.values() for n in ns}}

    def detect_raw(self, text: str, mode: str = "thorough", sensitivity: float = 0.35, progress=None,
                   domain: str | None = None) -> tuple[list[Span], dict]:
        """Unmerged findings from every stage (used by detect() and by bench/calibrate.py).
        domain: a document type from redactd/domains.py. Its GLiNER labels are ADDED to GLiNER's general labels in
        Thorough; in modes without GLiNER, GLiNER runs with only those labels."""
        t0 = time.perf_counter(); timings = {}
        raw = [Span(s, e, t, "rules", None, rid, [rules.WHY[rid]], ["rules"]) for s, e, t, rid in rules.detect_detailed(text)]
        timings["rules_ms"] = (time.perf_counter() - t0) * 1000
        extra = extra_labels(domain) if mode != "rules" else {}
        names = list(self.modes[mode])
        if extra and "gliner" not in names: names.append("gliner")
        for k, name in enumerate(names):
            t = time.perf_counter(); disp = MODEL_NAMES[name]
            cb = (lambda f, k=k, disp=disp: progress(f"Scanning with {disp}", 100 * (k + f) / len(names))) if progress else None
            if name == "gliner":
                labels = {**GLINER_LABELS, **extra} if "gliner" in self.modes[mode] else extra
                found = self.model(name)(text, sensitivity, cb, labels)
            else:
                found = self.model(name)(text, sensitivity, cb)
                if name == "distilled" and len(text) <= SECOND_LOOK_MAX: found += self.model(name).lines(text, sensitivity)
            for sp in found:
                raw.append(Span(sp.start, sp.end, sp.type, name, sp.score, sp.label, [f"{disp}: {sp.label.replace('_', ' ')} {sp.score:.2f}"], [name]))
            timings[f"{name}_ms"] = (time.perf_counter() - t) * 1000
        return raw, timings

    def detect(self, text: str, mode: str = "thorough", sensitivity: float = 0.35, options: Options | None = None,
               progress=None, domain: str | None = None) -> tuple[list[Span], dict]:
        t0 = time.perf_counter()
        raw, timings = self.detect_raw(text, mode, sensitivity, progress, domain)
        if progress: progress("Merging findings", 99)
        t = time.perf_counter()
        o = options or Options(sensitivity=sensitivity)
        out = finalize(text, raw, o)
        timings["finalize_ms"] = (time.perf_counter() - t) * 1000
        timings["total_ms"] = (time.perf_counter() - t0) * 1000
        return out, timings
