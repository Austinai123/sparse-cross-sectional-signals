#!/bin/bash
#SBATCH --job-name=lasso_day
#SBATCH --account=finm32800
#SBATCH --partition=caslake
#SBATCH --array=0-95
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=03:00:00
#SBATCH --output=logs/lasso_%A_%a.out

# One job per sampled trading day (one task per returns_YYYYMMDD.parquet file).
# Submit from the repo root:
#     mkdir -p logs && sbatch cluster/lasso_array.sbatch
# Re-submitting is safe: days whose output already exists are skipped.
# Inputs live in $DATA_DIR/minute_panel (default ~/lasso_data); outputs go to
# $DATA_DIR/lasso. The environment is a venv with numpy, pandas, scikit-learn,
# pyarrow and joblib (see README, "Running the LASSO on Midway").
set -euo pipefail

DATA_DIR="${DATA_DIR:-$HOME/lasso_data}"
module load python/3.11.9
source "$HOME/lassoenv/bin/activate"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1

mapfile -t FILES < <(ls "$DATA_DIR"/minute_panel/returns_*.parquet | sort)
if [ "$SLURM_ARRAY_TASK_ID" -ge "${#FILES[@]}" ]; then
    echo "task $SLURM_ARRAY_TASK_ID: only ${#FILES[@]} panel files, nothing to do"
    exit 0
fi
FILE="${FILES[$SLURM_ARRAY_TASK_ID]}"
STAMP="${FILE##*returns_}"
STAMP="${STAMP%.parquet}"
DAY="${STAMP:0:4}-${STAMP:4:2}-${STAMP:6:2}"
echo "task $SLURM_ARRAY_TASK_ID -> $DAY"
python src/run_lasso_day.py "$DAY" --data-dir "$DATA_DIR" --n-targets 5 --min-target-returns 200
