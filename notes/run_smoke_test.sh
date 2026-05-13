#!/usr/bin/env bash
# Run from repo root, or from anywhere: paths below are relative to failfast-repro/
cd "$(dirname "$0")/.." || exit 1

python failfast/failfast.py \
  --dataset_name math \
  --output_dir notes/outputs-smoke-test \
  --target_model_name Qwen/Qwen2.5-7B-Instruct \
  --dllm_dir Fast_dLLM_v2_1.5B \
  --num_questions 1 \
  --max_new_tokens 128 \
  --spec_len 10 \
  --drafter_thresholds 0.05 \
  --sweep_lowconf_threshold 0.4 \
  --sweep_max_spec_len 60 \
  --sweep_incr_len 10 \
  --log_level INFO \
  --overwrite
