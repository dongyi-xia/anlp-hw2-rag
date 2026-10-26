#!/bin/bash
# Gemma-3-27B: (1) classify each question as SHORT or LONG (closed@Q), to route between the short (G) and the
# sentence (LG) answers; (2) one prompt that picks the length itself (A+G), fixed chunks / hybrid RRF k=5.
# Practice and leaderboard questions. Nothing is submitted from here.
#SBATCH --job-name=hw2-route
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --exclude=babel-q5-24
#SBATCH --time=01:00:00
#SBATCH --output=/home/dongyix/hw2-route-%j.out

set -euo pipefail

ROOT=/data/user_data/dongyix/anlp-hw2
cd "$ROOT"
rsync -a /home/dongyix/anlp-hw2-staging/src/ "$ROOT/src/"
export HF_HOME="$ROOT/hf-cache"
export HF_TOKEN_PATH=/home/dongyix/.cache/huggingface/token
export TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

C="--config route=closed@Q --config AG=fixed:hybrid_rrf:5@AG"
for SET in practice:public_evaluation_data leaderboard:leaderboard_queries; do
    .venv/bin/python -u -m src.generate --questions hw2-public/${SET#*:}.json \
        --out outputs/route_gemma27b/${SET%%:*} --model google/gemma-3-27b-it --tp 2 --max-tokens 64 $C
done
rsync -a "$ROOT/outputs/" /home/dongyix/anlp-hw2-staging/outputs/
echo "ROUTE COMPLETE"
