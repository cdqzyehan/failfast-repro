from datasets import load_dataset
import sys

name = sys.argv[1]

if name == "aime":
    ds = load_dataset("HuggingFaceH4/aime_2024")["train"]
elif name == "math":
    ds = load_dataset("HuggingFaceH4/MATH-500")["test"]
elif name == "gpqa":
    ds = load_dataset("Idavidrein/gpqa", "gpqa_diamond")["train"]
elif name == "gsm8k":
    ds = load_dataset("openai/gsm8k", "main")["test"]
elif name == "humaneval":
    ds = load_dataset("openai/openai_humaneval")["test"]
else:
    raise ValueError(f"Unknown dataset: {name}")

print(len(ds))