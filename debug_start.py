import time
print("[Diagnostic] Starting import tests...")

try:
    start = time.time()
    print("[Diagnostic] Importing CrowdAnalyzer...")
    from ai.crowd_analyzer import CrowdAnalyzer
    print(f"[Diagnostic] Done in {time.time() - start:.2f}s")

    start = time.time()
    print("[Diagnostic] Importing AudioAnalyzer...")
    from ai.audio_analyzer import AudioAnalyzer
    print(f"[Diagnostic] Done in {time.time() - start:.2f}s")

    start = time.time()
    print("[Diagnostic] Importing RiskEngine...")
    from ai.risk_engine import RiskEngine
    print(f"[Diagnostic] Done in {time.time() - start:.2f}s")

    start = time.time()
    print("[Diagnostic] Initializing CrowdAnalyzer...")
    ca = CrowdAnalyzer()
    print(f"[Diagnostic] Done in {time.time() - start:.2f}s")

    start = time.time()
    print("[Diagnostic] Initializing AudioAnalyzer...")
    aa = AudioAnalyzer()
    print(f"[Diagnostic] Done in {time.time() - start:.2f}s")

    print("[Diagnostic] All modules loaded and initialized successfully!")
except Exception as e:
    print(f"[Diagnostic] ❌ Failed: {e}")
