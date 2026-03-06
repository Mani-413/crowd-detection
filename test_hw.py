print("Testing hardware detection...")
import os
import psutil
import platform

try:
    print("Testing CPU Count...")
    cores = os.cpu_count()
    print(f"Cores: {cores}")

    print("Testing RAM Check...")
    ram = psutil.virtual_memory().total
    print(f"RAM Total: {ram}")

    print("Testing Platform...")
    plat = platform.system()
    print(f"Platform: {plat}")

    print("All Hardware Checks OK")
except Exception as e:
    print(f"Hardware Check Failed: {e}")
