#!/bin/bash
# Answer the 150 leaderboard questions with our 4 candidate systems (2 readers x 2 retrieval setups), one job.
# Gemma-3-27B is split over both GPUs; Qwen2.5-7B uses one. Nothing is submitted from here.
#SBATCH --job-name=hw2-leaderboard
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=02:00:00
#SBATCH --output=/home/dongyix/hw2-leaderboard-%j.out

set -euo pipefail

ROOT=/data/user_data/dongyix/anlp-hw2
cd "$ROOT"
rsync -a /home/dongyix/anlp-hw2-staging/src/ "$ROOT/src/"
export HF_HOME="$ROOT/hf-cache"
# token saved by "hf auth login" on the login node (needed for gated models such as Gemma)
export HF_TOKEN_PATH=/home/dongyix/.cache/huggingface/token
export TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

Q=hw2-public/leaderboard_queries.json
.venv/bin/python -u -m src.generate --questions $Q --out outputs/leaderboard/gemma27b \
    --model google/gemma-3-27b-it --tp 2 \
    --config rrf_k5=fixed:hybrid_rrf:5 --config para_rrf_rerank_k5=paragraph:hybrid_rrf:5:rerank
.venv/bin/python -u -m src.generate --questions $Q --out outputs/leaderboard/qwen7b \
    --model Qwen/Qwen2.5-7B-Instruct \
    --config rrf_k5=fixed:hybrid_rrf:5 --config para_rrf_rerank_k5=paragraph:hybrid_rrf:5:rerank
rsync -a "$ROOT/outputs/" /home/dongyix/anlp-hw2-staging/outputs/
echo "LEADERBOARD COMPLETE"
