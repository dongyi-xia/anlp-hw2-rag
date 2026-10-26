#!/bin/bash
# One-time setup of the HW2 Python env on Babel. Runs on a compute node (/data is not visible from login nodes).
# Creates /data/user_data/dongyix/anlp-hw2/ with its own uv + Python 3.12 + .venv, separate from other projects.
#SBATCH --job-name=hw2-setup
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:45:00
#SBATCH --output=/home/dongyix/hw2-setup-%j.out

set -euo pipefail

ROOT=/data/user_data/dongyix/anlp-hw2
mkdir -p "$ROOT"/{src,data,outputs,logs,hf-cache}
cd "$ROOT"

export UV_INSTALL_DIR="$ROOT/tools"
export UV_PYTHON_INSTALL_DIR="$ROOT/python"
export UV_CACHE_DIR="$ROOT/uv-cache"
export UV_NO_MODIFY_PATH=1
UV="$UV_INSTALL_DIR/uv"

if [ ! -x "$UV" ]; then
    curl -LsSf https://astral.sh/uv/install.sh -o install-uv.sh
    sh install-uv.sh
fi

"$UV" python install 3.12
[ -d .venv ] || "$UV" venv --python 3.12 .venv

# Retrieval packages pinned to the Mac versions, so the saved BM25 / FAISS indexes load the same way.
# vllm picks its own torch / transformers.
"$UV" pip install --python .venv/bin/python \
    vllm \
    sentence-transformers==6.2.0 \
    bm25s==0.3.15 \
    PyStemmer==3.1.0 \
    faiss-cpu==1.15.1 \
    huggingface_hub

.venv/bin/python - <<'EOF'
import sys, importlib.metadata as m, torch
print(sys.version)
for p in ["vllm", "torch", "transformers", "sentence-transformers", "bm25s", "faiss-cpu", "PyStemmer", "numpy"]:
    print(f"{p}: {m.version(p)}")
print("CUDA available:", torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else "")
EOF
"$UV" pip freeze --python .venv/bin/python > requirements-babel.txt

echo "SETUP COMPLETE"
