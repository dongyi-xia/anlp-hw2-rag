#!/bin/bash
# Gemma-3-27B + fixed chunks / hybrid RRF k=5 with the longer-answer and no-refusal prompts (G, MG, LG),
# on the practice questions and the leaderboard questions. Nothing is submitted from here.
#SBATCH --job-name=hw2-prompts3
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --time=02:00:00
#SBATCH --output=/home/dongyix/hw2-prompts3-%j.out

set -euo pipefail

ROOT=/data/user_data/dongyix/anlp-hw2
cd "$ROOT"
rsync -a /home/dongyix/anlp-hw2-staging/src/ "$ROOT/src/"
export HF_HOME="$ROOT/hf-cache"
# token saved by "hf auth login" on the login node (needed for gated models such as Gemma)
export HF_TOKEN_PATH=/home/dongyix/.cache/huggingface/token
export TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

C="--config LG=fixed:hybrid_rrf:5@LG"
.venv/bin/python -u -m src.generate --questions hw2-public/public_evaluation_data.json \
    --out outputs/prompts3_gemma27b/practice --model google/gemma-3-27b-it --tp 2 --max-tokens 64 $C
.venv/bin/python -u -m src.generate --questions hw2-public/leaderboard_queries.json \
    --out outputs/prompts3_gemma27b/leaderboard --model google/gemma-3-27b-it --tp 2 --max-tokens 64 $C
rsync -a "$ROOT/outputs/" /home/dongyix/anlp-hw2-staging/outputs/
echo "PROMPTS3 COMPLETE"
