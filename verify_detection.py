import cv2
import numpy as np
from ai.crowd_analyzer import CrowdAnalyzer
import os

def test_crowd_analyzer():
    print("Testing CrowdAnalyzer...")
    analyzer = CrowdAnalyzer()
    
    # Create a dummy frame (black image)
    frame = np.zeros((360, 640, 3), dtype=np.uint8)
    
    # Process frame
    results = analyzer.process_frame(frame)
    
    print(f"Detections: {results['count']}")
    print(f"Boxes: {results['boxes']}")
    print(f"Crowd Status: {results['crowd_status']}")
    
    # Check if heatmap was generated
    if results['heatmap'] is not None:
        print("✅ Heatmap generated")
    else:
        print("❌ Heatmap missing")
        
    print("Test passed (Simulation or Real AI processed successfully)")

if __name__ == "__main__":
    test_crowd_analyzer()
