print("Testing Torch on Python 3.13...")
import time
start = time.time()
try:
    import torch
    print(f"Torch imported successfully in {time.time() - start:.2f}s")
    print(f"CUDA Available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU Name: {torch.cuda.get_device_name(0)}")
except Exception as e:
    print(f"Torch import failed: {e}")
