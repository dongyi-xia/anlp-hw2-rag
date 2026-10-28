#!/bin/bash
# Gemma-3-27B on the unseen test questions: the three planned system outputs, fixed chunks / hybrid RRF k=5.
#   LG     one sentence, never refuse            -> system_output_1
#   G      short answer, never refuse            -> system_output_3
#   route  Gemma SHORT / LONG label (closed@Q)   -> combined with G and LG into system_output_2 (src/route_answers.py)
# The questions file must be at hw2-public/$Q under ROOT. Nothing is submitted from here.
# Late-day test sets: sbatch --export=ALL,Q=test_set_day_3.json,OUT=outputs/test_day3_gemma27b run_test.sbatch
#SBATCH --job-name=hw2-test
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:2
#SBATCH --cpus-per-task=8
#SBATCH --mem=96G
#SBATCH --exclude=babel-q5-24,babel-o5-20
#SBATCH --time=01:00:00
#SBATCH --output=/home/dongyix/hw2-test-%j.out

set -euo pipefail

ROOT=/data/user_data/dongyix/anlp-hw2
Q=${Q:-test_questions.json}
OUT=${OUT:-outputs/test_gemma27b}
cd "$ROOT"
rsync -a /home/dongyix/anlp-hw2-staging/src/ "$ROOT/src/"
rsync -a "/home/dongyix/anlp-hw2-staging/hw2-public/$Q" "$ROOT/hw2-public/"
export HF_HOME="$ROOT/hf-cache"
export HF_TOKEN_PATH=/home/dongyix/.cache/huggingface/token
export TOKENIZERS_PARALLELISM=false
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

C="--config LG=fixed:hybrid_rrf:5@LG --config G=fixed:hybrid_rrf:5@G --config route=closed@Q"
.venv/bin/python -u -m src.generate --questions "hw2-public/$Q" \
    --out "$OUT" --model google/gemma-3-27b-it --tp 2 --max-tokens 64 $C
rsync -a "$ROOT/outputs/" /home/dongyix/anlp-hw2-staging/outputs/
echo "TEST COMPLETE"
