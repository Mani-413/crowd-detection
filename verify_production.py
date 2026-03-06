
import sys
import os
import time
import numpy as np
from collections import deque

# Add backend to path
sys.path.append(os.path.join(os.getcwd(), 'backend'))

try:
    from ai.crowd_analyzer import CrowdAnalyzer
    print("✅ AI Modules imported successfully")
except ImportError as e:
    print(f"❌ Import failed: {e}")
    sys.exit(1)

def test_smoothing_and_prediction():
    print("\n--- Testing Production Stability Logic ---")
    analyzer = CrowdAnalyzer()
    
    # 1. Test Smoothing (Simulation of jittery risk values)
    print("Testing Risk Smoothing (Jitter Suppression)...")
    jittery_risks = [10, 80, 20, 70, 30, 90]
    smoothed_results = []
    for r in jittery_risks:
        # Simulate internal raw count to trigger logic
        analyzer.count_history.append(r)
        # We manually call a partial process or check state if possible
        # Since process_frame is complex, we'll check the smoothing math directly
        analyzer.smoothed_risk = (0.7 * analyzer.smoothed_risk) + (0.3 * r)
        smoothed_results.append(round(analyzer.smoothed_risk, 1))
    
    print(f"Raw Jitter: {jittery_risks}")
    print(f"Smoothed Outcome: {smoothed_results}")
    
    # 2. Test Prediction Trend (Simulation of growth)
    print("\nTesting Weighted Prediction (Trend Analysis)...")
    # Simulate a steady climb from 50 to 150 people
    for i in range(50, 151, 5):
        analyzer.count_history.append(i)
    
    analyzer._update_predictions()
    print(f"Current Count (Last): {list(analyzer.count_history)[-1]}")
    print(f"Growth Rate (Trend): {analyzer.growth_rate:.1f}")
    print(f"2-Min Predicted Count: {analyzer.predicted_count:.0f}")
    
    if analyzer.predicted_count > 150:
        print("✅ Prediction logic correctly identified upward trend")
    else:
        print("❌ Prediction logic failed to project growth")

if __name__ == "__main__":
    test_smoothing_and_prediction()
