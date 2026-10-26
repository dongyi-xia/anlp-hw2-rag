#!/bin/bash
# Build dense indexes with larger embedding models (bge-base, bge-large) for the fixed and paragraph chunks,
# then score retrieval answer recall@k on the practice set for bge-small / bge-base / bge-large.
#SBATCH --job-name=hw2-embedders
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=48G
#SBATCH --time=02:00:00
#SBATCH --output=/home/dongyix/hw2-embedders-%j.out

set -euo pipefail

ROOT=/data/user_data/dongyix/anlp-hw2
cd "$ROOT"
rsync -a /home/dongyix/anlp-hw2-staging/src/ "$ROOT/src/"
export HF_HOME="$ROOT/hf-cache"
export TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

for MODEL in BAAI/bge-base-en-v1.5 BAAI/bge-large-en-v1.5; do
    for CH in fixed paragraph; do
        # skip if this index was already built (e.g. before a preemption)
        [ -f "data/index/$CH/dense-${MODEL#*/}/index.faiss" ] && continue
        .venv/bin/python -u -m src.retrieval.search build --chunks $CH --model $MODEL --skip-bm25
    done
done
.venv/bin/python -u -m src.eval_retrieval --models BAAI/bge-small-en-v1.5 BAAI/bge-base-en-v1.5 BAAI/bge-large-en-v1.5 \
    --chunkings fixed paragraph --suffix _embedders
mkdir -p /home/dongyix/anlp-hw2-staging/results
rsync -a "$ROOT/results/" /home/dongyix/anlp-hw2-staging/results/
echo "EMBEDDERS COMPLETE"
