#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
REPRO_ROOT="$(cd "$REPO_DIR/.." && pwd)"
cd "$REPO_DIR"

OUTPUT_DIR="${OUTPUT_DIR:-$REPRO_ROOT/outputs_failfast_7b}"
DLLM_DIR="${DLLM_DIR:-$REPRO_ROOT/Fast_dLLM_v2_1.5B}"
PYTHON_BIN="${PYTHON_BIN:-python}"

mkdir -p "$OUTPUT_DIR/logs"

TARGET_MODEL="Qwen/Qwen2.5-7B-Instruct"
TARGET_CLEAN="${TARGET_MODEL#Qwen/}"
# DATASETS=(math aime gsm8k gpqa humaneval)
DATASETS=(math)

# for DATASET_NAME in "${DATASETS[@]}"; do
# #   NUM_QUESTIONS="$($PYTHON_BIN scripts_local/get_dataset_len.py "$DATASET_NAME")"
#   NUM_QUESTIONS=10
#   LOGFILE="${OUTPUT_DIR}/logs/dllm_${TARGET_CLEAN}_${DATASET_NAME}.ansi"

#   echo "=== Fast-dLLM sweep | target=${TARGET_MODEL} | dataset=${DATASET_NAME} | N=${NUM_QUESTIONS} ===" | tee "$LOGFILE"

#   for FREQ in $(seq 3 20); do
#     echo ">>> spec_len=${FREQ}" | tee -a "$LOGFILE"
#     $PYTHON_BIN failfast.py \
#       --dataset_name "${DATASET_NAME}" \
#       --output_dir "${OUTPUT_DIR}" \
#       --target_model_name "${TARGET_MODEL}" \
#       --dllm_dir "${DLLM_DIR}" \
#       --num_questions "${NUM_QUESTIONS}" \
#       --spec_len "${FREQ}" \
#       --max_new_tokens 1024 \
#       --drafter_thresholds 0.9 \
#       --log_level INFO \
#       --run_dllm_sf \
#       --baseline_sweep \
#       --overwrite 2>&1 | tee -a "$LOGFILE"
#   done
# done

SPEC_LEN=8
DRAFTER_THRESHOLD=0.9
DATASET_NAME="math"
NUM_QUESTIONS=10
LOGFILE="${OUTPUT_DIR}/logs/dllm_${TARGET_CLEAN}_${DATASET_NAME}.ansi"

echo ">>> spec_len=${SPEC_LEN}, threshold=${DRAFTER_THRESHOLD}" | tee -a "$LOGFILE"
$PYTHON_BIN failfast.py \
  --dataset_name "${DATASET_NAME}" \
  --output_dir "${OUTPUT_DIR}" \
  --target_model_name "${TARGET_MODEL}" \
  --dllm_dir "${DLLM_DIR}" \
  --num_questions "${NUM_QUESTIONS}" \
  --spec_len "${SPEC_LEN}" \
  --max_new_tokens 1024 \
  --drafter_thresholds "${DRAFTER_THRESHOLD}" \
  --log_level INFO \
  --run_dllm_sf \
  --baseline_sweep \
  --overwrite 2>&1 | tee -a "$LOGFILE"