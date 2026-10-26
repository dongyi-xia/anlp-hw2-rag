#!/bin/bash
# Gemma-3-27B, longer answers (prompt XG: one or two sentences of about 20-35 words, never refuse), fixed chunks /
# hybrid RRF k=5. Leaderboard questions only. Nothing is submitted from here.
#SBATCH --job-name=hw2-long
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --exclude=babel-q5-24,babel-o5-20
#SBATCH --time=01:00:00
#SBATCH --output=/home/dongyix/hw2-long-%j.out

set -euo pipefail

ROOT=/data/user_data/dongyix/anlp-hw2
cd "$ROOT"
rsync -a /home/dongyix/anlp-hw2-staging/src/ "$ROOT/src/"
export HF_HOME="$ROOT/hf-cache"
export HF_TOKEN_PATH=/home/dongyix/.cache/huggingface/token
export TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

.venv/bin/python -u -m src.generate --questions hw2-public/leaderboard_queries.json \
    --out outputs/long_gemma27b/leaderboard --model google/gemma-3-27b-it --tp 2 --max-tokens 96 \
    --config XG=fixed:hybrid_rrf:5@XG
rsync -a "$ROOT/outputs/" /home/dongyix/anlp-hw2-staging/outputs/
echo "LONG COMPLETE"
