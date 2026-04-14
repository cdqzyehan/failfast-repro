# FailFast Repro Notes

## First successful run
- dataset: math
- target model: Qwen/Qwen2.5-7B-Instruct
- dllm_dir: ../Fast_dLLM_v2_1.5B
- num_questions: 1
- max_new_tokens: 128
- spec_len: 10
- drafter_thresholds: 0.05
- sweep_lowconf_threshold: 0.4
- sweep_max_spec_len: 60
- sweep_incr_len: 10

## TODO
- increase num_questions
- compare different spec_len
- locate diffusion-step control in Fast_dLLM_v2_1.5B