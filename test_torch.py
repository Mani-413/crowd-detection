print("Testing torch import...")
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"
import torch
print(f"Torch version: {torch.__version__}")
print("Checking CUDA...")
print(f"CUDA Available: {torch.cuda.is_available()}")
print("Torch OK")
