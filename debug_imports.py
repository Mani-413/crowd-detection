import sys
print("1. Start script")
sys.stdout.flush()

print("2. Import cv2")
import cv2
print("   cv2 OK")
sys.stdout.flush()

print("3. Import numpy")
import numpy as np
print("   numpy OK")
sys.stdout.flush()

print("4. Import torch")
import torch
print("   torch OK")
sys.stdout.flush()

print("5. Import ultralytics")
from ultralytics import YOLO
print("   ultralytics OK")
sys.stdout.flush()

print("6. Import sounddevice")
import sounddevice as sd
print("   sounddevice OK")
sys.stdout.flush()

print("7. All core imports OK")
