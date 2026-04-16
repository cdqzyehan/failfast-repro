#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPRO_ROOT="$(cd "$REPO_DIR/.." && pwd)"
cd "$REPO_DIR"

OUTPUT_DIR="${OUTPUT_DIR:-$REPRO_ROOT/outputs_failfast}"
mkdir -p "$OUTPUT_DIR"

bash scripts_local/run_ar_sweeps.sh
bash scripts_local/run_fastdllm_sweeps.sh
bash scripts_local/run_failfast_sweeps.sh

python scripts_local/export_tables.py \
  --logs_dir "$OUTPUT_DIR/logs" \
  --out_root "$OUTPUT_DIR" \
  --engine vLLM_A6000

echo "Done."
echo "Logs:      $OUTPUT_DIR/logs"
echo "CSV:       $OUTPUT_DIR/csv"
echo "Markdown:  $OUTPUT_DIR/markdown"
echo "LaTeX:     $OUTPUT_DIR/latex"
echo "Pickles:   $OUTPUT_DIR/pickles"
echo "Figures:   $OUTPUT_DIR/figures"