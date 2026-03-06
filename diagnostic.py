import cv2
import numpy as np
import os
from ai.crowd_analyzer import CrowdAnalyzer

def run_diagnostic():
    results_text = []
    results_text.append("Running Detection Diagnostic...")
    
    analyzer = CrowdAnalyzer()
    results_text.append(f"Model loaded: {analyzer.model is not None}")
    
    # Try to find a video file in uploads
    upload_dir = "uploads"
    files = [f for f in os.listdir(upload_dir) if f.endswith('.mp4')]
    if not files:
        results_text.append("No video files found in uploads/")
        save_results(results_text)
        return
        
    video_path = os.path.join(upload_dir, files[0])
    results_text.append(f"Testing on video: {video_path}")
    
    cap = cv2.VideoCapture(video_path)
    ret, frame = cap.read()
    if not ret:
        results_text.append("Could not read frame from video.")
        save_results(results_text)
        return
        
    frame = cv2.resize(frame, (640, 360))
    results = analyzer.process_frame(frame)
    
    results_text.append(f"Detection Success: {results['count']} people found.")
    results_text.append(f"Confidence Threshold used: {analyzer.conf_threshold}")
    results_text.append(f"Device used: {analyzer._device}")
    
    # Save the output frame to see the boxes
    output_path = "diagnostic_output.jpg"
    cv2.imwrite(output_path, results['heatmap'])
    results_text.append(f"Output image saved to {output_path}")
    
    cap.release()
    save_results(results_text)

def save_results(lines):
    with open("diag_results.txt", "w") as f:
        f.write("\n".join(lines))
    print("Results saved to diag_results.txt")

if __name__ == "__main__":
    run_diagnostic()
