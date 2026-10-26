#!/bin/bash
# Run src.generate on one GPU. All arguments are passed through, e.g.
#   sbatch run_generate.sbatch --out outputs/test --limit 10 --config rrf_rerank_k5=fixed:hybrid_rrf:5:rerank
#SBATCH --job-name=hw2-generate
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=01:00:00
#SBATCH --output=/home/dongyix/hw2-generate-%j.out

set -euo pipefail

ROOT=/data/user_data/dongyix/anlp-hw2
cd "$ROOT"
# pick up the latest code (rsynced from the Mac into the home staging folder)
rsync -a /home/dongyix/anlp-hw2-staging/src/ "$ROOT/src/"
export HF_HOME="$ROOT/hf-cache"
# token saved by "hf auth login" on the login node (needed for gated models such as Gemma)
export HF_TOKEN_PATH=/home/dongyix/.cache/huggingface/token
export TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

.venv/bin/python -u -m src.generate "$@"
# copy outputs back to home, which the login node (and so the Mac) can reach
rsync -a "$ROOT/outputs/" /home/dongyix/anlp-hw2-staging/outputs/
echo "GENERATE COMPLETE"
