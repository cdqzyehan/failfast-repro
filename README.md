# failfast-repro

My reproduction and experiments for FailFast.

## Structure
- failfast/: original paper repo
- Fast_dLLM_v2_1.5B/: external dLLM dependency
- outputs/: experiment outputs
- logs/: logs
- notes/: notes and scripts
- local scripts/run_failfast_7b.sh


## Installation Key Points
- vast.ai-setup: sudo usermod -aG sudo user
- conda init问题, "source ~/.bashrc" before activate conda
- 创建环境问题: 
    ```
    conda env create -f environment.yaml
    conda activate vllm_dllm
    ```
- Fast_dLLM_v2_1.5B问题：(缺safe.tensors)
  - 更换Fast_dLLM_v2_1.5B源:
  ```  
  git clone https://huggingface.co/Efficient-Large-Model/Fast_dLLM_v2_1.5B
  cd Fast_dLLM_v2_1.5B
  git remote set-url origin https://github.com/ruipeterpan/Fast_dLLM_v2_1.5B.git
  git fetch origin
  git checkout main
  git reset --hard origin/main
  ```
- 删除git问题
  ```
  rm -rf Fast_dLLM_v2_1.5B/.git
  rm -rf failfast/.git

  git rm --cached Fast_dLLM_v2_1.5B
  git rm --cached failfast
  ```