#!/bin/bash
# Gemma-3-27B on the practice questions: more chunks (k=10) and paragraph chunks + reranking,
# each with the short (G) and sentence (LG) prompts. Nothing is submitted from here.
#SBATCH --job-name=hw2-retr
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --exclude=babel-q5-24
#SBATCH --time=02:00:00
#SBATCH --output=/home/dongyix/hw2-retr-%j.out

set -euo pipefail

ROOT=/data/user_data/dongyix/anlp-hw2
cd "$ROOT"
rsync -a /home/dongyix/anlp-hw2-staging/src/ "$ROOT/src/"
export HF_HOME="$ROOT/hf-cache"
# token saved by "hf auth login" on the login node (needed for gated models such as Gemma)
export HF_TOKEN_PATH=/home/dongyix/.cache/huggingface/token
export TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

C=""
for V in G LG; do
    C="$C --config rrf_k10_$V=fixed:hybrid_rrf:10@$V --config para_rerank_k5_$V=paragraph:hybrid_rrf:5:rerank@$V"
    C="$C --config para_rerank_k10_$V=paragraph:hybrid_rrf:10:rerank@$V"
done
.venv/bin/python -u -m src.generate --questions hw2-public/public_evaluation_data.json \
    --out outputs/retrieval_gemma27b/practice --model google/gemma-3-27b-it --tp 2 --max-tokens 64 $C
rsync -a "$ROOT/outputs/" /home/dongyix/anlp-hw2-staging/outputs/
echo "RETR COMPLETE"
