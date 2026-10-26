#!/bin/bash
# Copy code + data from the staging folder in home (filled by rsync from the Mac through the login node)
# into /data/user_data/dongyix/anlp-hw2, keeping the same layout as the Mac project. Safe to re-run.
#SBATCH --job-name=hw2-sync
#SBATCH --account=cp3a
#SBATCH --partition=preempt
#SBATCH --qos=preempt_qos
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:15:00
#SBATCH --output=/home/dongyix/hw2-sync-%j.out

set -euo pipefail

STAGE=/home/dongyix/anlp-hw2-staging
ROOT=/data/user_data/dongyix/anlp-hw2
mkdir -p "$ROOT"/{data,hw2-public}

rsync -a "$STAGE/src/" "$ROOT/src/"
rsync -a "$STAGE/chunks/" "$ROOT/data/chunks/"
rsync -a "$STAGE/index/" "$ROOT/data/index/"
rsync -a "$STAGE"/*.json "$ROOT/hw2-public/"

echo "files: $(find "$ROOT"/src "$ROOT"/data "$ROOT"/hw2-public -type f | wc -l)"
echo "bytes: $(find "$ROOT"/src "$ROOT"/data "$ROOT"/hw2-public -type f -printf '%s\n' | awk '{s+=$1} END {print s}')"
du -sh --apparent-size "$ROOT"/src "$ROOT"/data/* "$ROOT"/hw2-public
echo "SYNC COMPLETE"
