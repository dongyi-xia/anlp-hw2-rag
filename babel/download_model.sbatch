#!/bin/bash
# Get an answer-writing model onto Babel. First looks for it in the shared folders (/data/models, /data/hf_cache);
# only if it's not there, downloads it into anlp-hw2/hf-cache. Downloads resume, so a preempted job can re-run.
# Usage: sbatch download_model.sbatch [repo_id]   (default Qwen/Qwen2.5-7B-Instruct)
#SBATCH --job-name=hw2-download
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/home/dongyix/hw2-download-%j.out

set -euo pipefail

REPO=${1:-Qwen/Qwen2.5-7B-Instruct}
NAME=${REPO#*/}
ROOT=/data/user_data/dongyix/anlp-hw2
export HF_HOME="$ROOT/hf-cache"
# token saved by "hf auth login" on the login node (needed for gated models such as Gemma)
export HF_TOKEN_PATH=/home/dongyix/.cache/huggingface/token

echo "== looking for a complete copy of $REPO in the shared HF cache"
# Only counts if a snapshot folder has the full set of weight shards (a bare cache entry can be just metadata).
SHARED=/data/hf_cache/hub/models--${REPO//\//--}
for snap in "$SHARED"/snapshots/*/; do
    [ -f "$snap/model.safetensors.index.json" ] || continue
    need=$(grep -o '"[^"]*\.safetensors"' "$snap/model.safetensors.index.json" | sort -u | wc -l)
    have=$(ls "$snap"/*.safetensors 2>/dev/null | wc -l)
    echo "$snap: $have of $need weight files"
    if [ "$have" -eq "$need" ]; then
        du -shL "$snap"
        echo "FOUND COMPLETE COPY IN SHARED CACHE: $snap (not downloading)"
        exit 0
    fi
done
echo "no complete shared copy"

echo "== downloading $REPO into $HF_HOME"
# one --exclude per pattern (extra words after a single --exclude are read as file names to download)
"$ROOT/.venv/bin/hf" download "$REPO" --exclude "*.pth" --exclude "*.bin" --exclude "original/*"
CACHE="$HF_HOME/hub/models--${REPO//\//--}"
REV=$(cat "$CACHE/refs/main")
SNAP="$CACHE/snapshots/$REV"
need=$(grep -o '"[^"]*\.safetensors"' "$SNAP/model.safetensors.index.json" | sort -u | wc -l)
have=$(ls "$SNAP"/*.safetensors 2>/dev/null | wc -l)
du -shL "$SNAP"
echo "$REV  <- revision (commit) downloaded; $have of $need weight files"
[ "$have" -eq "$need" ] || { echo "DOWNLOAD INCOMPLETE"; exit 1; }
echo "DOWNLOAD COMPLETE"
