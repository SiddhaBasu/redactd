#!/usr/bin/env bash
# The no-LLM tuning loop, on this computer's CPU. Nothing is sent anywhere except the one-off model download.
#   bash scripts/tune_home.sh                 # usual run: ~6,000 new synthetic docs, search, confirm, report
#   bash scripts/tune_home.sh --scale 10      # more documents (slower, steadier numbers)
# Then read bench/out/tune/REPORT.md. If the verdict is ACCEPT:  python bench/autotune.py apply
# Details: docs/TUNING.md
set -euo pipefail
cd "$(dirname "$0")/.."
[ -d .venv ] || python3 -m venv .venv
. .venv/bin/activate
if ! python -c "import onnxruntime, tokenizers, numpy, cryptography, gliner, torch" 2>/dev/null; then
  pip install -q --upgrade pip
  if [ "$(uname -s)" = Linux ]; then pip install -q torch --index-url https://download.pytorch.org/whl/cpu; else pip install -q torch; fi
  pip install -q onnxruntime tokenizers numpy cryptography "gliner>=0.2.30"
fi
bash scripts/fetch_models.sh >/dev/null    # skips files that are already there; redactd-small needs HF_TOKEN once
export TOKENIZERS_PARALLELISM=false
python bench/autotune.py all "$@" 2>&1 | grep -v "incorrect regex pattern"
echo; sed -n '1,8p' bench/out/tune/REPORT.md
