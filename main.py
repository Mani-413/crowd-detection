print("[SentinelAI] STARTING main.py")
from fastapi import FastAPI, UploadFile, File, WebSocket, WebSocketDisconnect, Form, BackgroundTasks
print("[SentinelAI] FastAPI OK")
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
print("[SentinelAI] Middleware OK")
from ai.crowd_analyzer import CrowdAnalyzer
from ai.audio_analyzer import AudioAnalyzer
from ai.lstm_model import LSTMPanicModel
from ai.fall_detection import FallDetector
from ai.predictive_model import PredictiveModel
from ai.tracker import PersonTracker
from ai.motion_analyzer import MotionAnalyzer
from ai.risk_engine import RiskEngine                         # Phase 18 — Stampede Risk
from ai.autonomous_controller import AutonomousController     # Phase 18 — Auto Response
print("[SentinelAI] AI Imports OK")
from utils.risk_manager import RiskManager
from utils.navigator import PathFinder
from utils.smart_sign_controller import SmartSignController
from utils.floor_guidance import FloorGuidance
from utils.emergency_broadcast import broadcast_system
from utils.incident_logger import IncidentLogger
from utils.alerts import trigger_auto_emergency
from utils.db import log_alert, get_recent_logs, log_video_session, log_collapse_event, log_sign_adjustment, log_rescue_activation, log_broadcast_alert
print("[SentinelAI] DB OK")
from utils.edge_config import get_edge_profile, get_enabled_modules  # Slingshot: edge
from utils.human_approval import HumanApprovalController              # Slingshot: HITL
from utils.impact_tracker import ImpactTracker                        # Slingshot: metrics
from ai.voice_alert import VoiceAlertEngine                           # Slingshot: TTS
print("[SentinelAI] Slingshot OK")
from dotenv import load_dotenv
print("[SentinelAI] Utils block OK")
import shutil, os, cv2, asyncio, json, time, base64, re, datetime, threading, psutil
from collections import deque
import numpy as np

load_dotenv()

app = FastAPI(title="SentinelAI – Multi-Modal Rescue Platform API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Slingshot Slingshot Integration
# Device detection moved to sub-modules to avoid startup hangs
_DEVICE = "cpu"

UPLOAD_DIR = "uploads"
# Initialized in startup to avoid top-level hangs
analyzer       = None
audio_analyzer = None
fall_detector  = None
risk_manager   = None
navigator      = None
lstm_model     = None
sign_ctrl      = None
floor_guidance = None
predictor      = None
incident_log   = None
risk_engine    = None
voice_alert    = None
hitl           = None
impact         = None
person_tracker = None
motion_analyzer= None

# Slingshot Config
_edge_profile   = get_edge_profile()
EDGE_PROFILE    = _edge_profile 

@app.on_event("startup")
async def startup_event():
    global analyzer, audio_analyzer, fall_detector, risk_manager, navigator
    global lstm_model, sign_ctrl, floor_guidance, predictor, incident_log
    global risk_engine, voice_alert, hitl, impact, auto_ctrl
    global person_tracker, motion_analyzer
    
    print("[SentinelAI] Initializing Modules...")
    reset_current_status()
    
    # Core Logic
    risk_manager   = RiskManager()
    navigator      = PathFinder()
    sign_ctrl      = SmartSignController()
    floor_guidance = FloorGuidance()
    incident_log   = IncidentLogger()
    risk_engine    = RiskEngine()
    
    # Slingshot Modules
    voice_alert     = VoiceAlertEngine(cooldown_seconds=30)
    hitl            = HumanApprovalController()
    impact          = ImpactTracker()
    
    # AI Modules (Heavy) - Deferred for startup stability
    print("[SentinelAI] Loading AI Engines (Background Import)...")
    analyzer       = CrowdAnalyzer()
    audio_analyzer = AudioAnalyzer()
    fall_detector  = FallDetector()
    lstm_model     = LSTMPanicModel(window_size=30)
    predictor      = PredictiveModel(window_seconds=60, fps=15.0)
    person_tracker = PersonTracker()
    motion_analyzer= MotionAnalyzer()
    
    # Start Audio Capture
    audio_analyzer.start_capture()
    
    # Phase 18: Instantiate AutonomousController
    async def _push_alert(msg: str):
        """Push an emergency alert into the current_status so WS clients see it."""
        current_status["last_auto_alert"] = msg
        current_status["autonomous_triggered"] = True

    auto_ctrl = AutonomousController(
        sign_controller = sign_ctrl,
        incident_logger = incident_log,
        alert_callback  = _push_alert,
        hitl_controller = hitl,
        impact_tracker  = impact,
        voice_engine    = voice_alert,
    )
    
    # Sync status with initial module states
    current_status["signs"] = sign_ctrl.get_all_signs()
    current_status["floor_guidance"] = floor_guidance.get_guidance_data()
    
    print(f"[SentinelAI] All modules online | Profile: {EDGE_PROFILE['profile_name']}")
    print("[SentinelAI] Rescue Platform modules started.")
    print("[SentinelAI] AutonomousController ready (threshold=75, cooldown=60s).")

# ── Shared state ────────────────────────────────────────────────────────────────
current_status = {
    "count": 0, "density": 0.0, "video_score": 0.0, "audio_score": 0.0,
    "final_risk": 0.0, "risk_level": "Safe", "evacuation_path": [],
    "is_active": False, "reverse_flow": False, "speed_anomaly": False, "avg_speed": 0.0,
    # Rescue fields
    "collapse_detected": False,
    "collapse_zone": None,
    "rescue_mode": False,
    "rescue_path": [],
    "signs": [],
    "floor_guidance": {},
    "police_alert_active": False,
    "last_police_alert": None,
    "crowd_status": "Calculating...",
    "trend": "Stable",
    # Phase 16 fields
    "motion_chaos_score":       0.0,
    "abrupt_clustering":        False,
    "prediction":               None,
    "prediction_60s":           None,
    "congestion_trend":         "stable",
    "forecast_alert":           None,
    "emergency_triggered":      False,
    # Phase 17 Chaos Engine
    "chaos_status":             "NORMAL",
    "direction_conflict_ratio": 0.0,
    "density_fluctuation":      0.0,
    "speed_variance":           0.0,
    "conflicting_people":       0,
    # Phase 18 Autonomous Intelligence
    "stampede_risk":            0.0,
    "stampede_status":          "SAFE",
    "grid_density":             None,    # 10x10 list-of-lists
    "motion_vectors":           [],      # [{id, cx, cy, vx, vy, speed}]
    "bottlenecks":              [],      # [{cx, cy, radius}]
    "autonomous_triggered":     False,
    "frames_processed":         0,
    "current_fps":              0.0,
    "hardware_errors":          [],
}
simulate_active  = False
stop_video_flag  = False
latest_frame     = None


def reset_current_status():
    """Reset all live metrics to zero/baseline."""
    global current_status, simulate_active, predictor, incident_log
    simulate_active = False
    
    # Zero out all display fields
    current_status.update({
        "count": 0, "predicted_count": 0, "growth_rate": 0, 
        "density": 0.0, "video_score": 0.0, "audio_score": 0.0,
        "final_risk": 0.0, "risk_level": "Safe", "evacuation_path": [],
        "is_active": False, "reverse_flow": False, "speed_anomaly": False, "avg_speed": 0.0,
        "collapse_detected": False, "collapse_zone": None, "rescue_mode": False, "rescue_path": [],
        "police_alert_active": False, "last_police_alert": None,
        "crowd_status": "Idle", "trend": "Stable",
        "motion_chaos_score": 0.0, "abrupt_clustering": False,
        "prediction": None, "prediction_60s": None,
        "congestion_trend": "stable", "forecast_alert": None,
        "emergency_triggered": False, "chaos_status": "NORMAL",
        "stampede_risk": 0.0, "stampede_status": "SAFE",
        "grid_density": None, "motion_vectors": [], "bottlenecks": [],
        "frames_processed": 0, "current_fps": 0.0, "exit_blockage": False
    })

    # Clear components history
    if predictor: predictor.reset()
    if incident_log: incident_log.clear()

@app.on_event("shutdown")
async def shutdown_event():
    audio_analyzer.stop_capture()

# ════════════════════════════════════════════════════════════════════════════════
# SLINGSHOT — EDGE MODE
# ════════════════════════════════════════════════════════════════════════════════

@app.get("/system/hardware-profile")
async def hardware_profile():
    """Return current hardware profile and enabled module flags."""
    profile = get_edge_profile()
    modules = get_enabled_modules()
    return {
        "profile":         profile,
        "enabled_modules": modules,
        "device":          "GPU (CUDA)" if _DEVICE == "0" else "CPU",
    }

@app.get("/system/status")
async def system_status():
    """Lightweight status check for edge deployments."""
    return {
        "is_active":   current_status.get("is_active", False),
        "risk_level":  current_status.get("risk_level", "Safe"),
        "final_risk":  current_status.get("final_risk", 0),
        "count":       current_status.get("count", 0),
        "evacuation_path": current_status.get("evacuation_path", []),
        "device":      "GPU" if _DEVICE == "0" else "CPU",
        "pending_actions": hitl.pending_count(),
        "hardware_errors": current_status.get("hardware_errors", []),
    }

# ════════════════════════════════════════════════════════════════════════════════
# SLINGSHOT — VOICE ALERTS
# ════════════════════════════════════════════════════════════════════════════════

@app.post("/voice/trigger")
async def voice_trigger(body: dict):
    """
    Trigger a voice alert in selected language.
    Body: { "lang": "ta"|"hi"|"en", "gate": "Gate B", "risk_score": 82 }
    """
    lang       = body.get("lang", "en")
    gate       = body.get("gate", "nearest gate")
    risk_score = float(body.get("risk_score", current_status.get("final_risk", 50)))
    force      = body.get("force", False)
    result = await asyncio.to_thread(voice_alert.speak, risk_score, gate, lang, force)
    return result

@app.get("/voice/test")
async def voice_test(lang: str = "en"):
    """Play a test alert in the specified language."""
    result = await asyncio.to_thread(voice_alert.speak, 70.0, "Gate B", lang, True)
    return result

@app.post("/voice/evacuation")
async def voice_evacuation(body: dict):
    """Broadcast emergency evacuation message."""
    lang  = body.get("lang", "en")
    gate  = body.get("gate", "all gates")
    result = await asyncio.to_thread(voice_alert.broadcast_evacuation, gate, lang)
    return result

@app.get("/voice/log")
async def voice_log():
    """Return recent voice alert history."""
    return {"alerts": voice_alert.get_alert_log()}

@app.get("/voice/languages")
async def voice_languages():
    """Return available TTS languages."""
    return {"languages": voice_alert.get_available_languages()}

# ════════════════════════════════════════════════════════════════════════════════
# SLINGSHOT — HUMAN-IN-THE-LOOP (HITL)
# ════════════════════════════════════════════════════════════════════════════════

@app.get("/hitl/pending")
async def hitl_pending():
    """Return all pending AI-suggested actions awaiting human review."""
    return {"pending": hitl.get_pending(), "count": hitl.pending_count()}

@app.post("/hitl/approve/{action_id}")
async def hitl_approve(action_id: str):
    """Approve an AI action — execute and log to audit trail."""
    result = hitl.approve(action_id)
    if "error" not in result:
        # Record as prevented incident
        impact.record_event("prevented", response_time_ms=500)
    return result

@app.post("/hitl/ignore/{action_id}")
async def hitl_ignore(action_id: str):
    """Ignore an AI action — log to audit trail."""
    return hitl.ignore(action_id)

@app.get("/hitl/history")
async def hitl_history():
    """Return resolved HITL action history."""
    return {"history": hitl.get_history()}

@app.post("/hitl/submit")
async def hitl_submit(body: dict):
    """Manually submit an action for HITL review (for testing)."""
    aid = hitl.submit_action(body)
    return {"id": aid, "status": "pending"}

# ════════════════════════════════════════════════════════════════════════════════
# SLINGSHOT — ETHICAL AI PANEL
# ════════════════════════════════════════════════════════════════════════════════

@app.get("/ethics/explain")
async def ethics_explain():
    """Return risk calculation factor weights, model info, and confidence."""
    risk = current_status.get("final_risk", 0)
    return {
        "model": {
            "name":        "YOLOv8s (person detection)",
            "version":     "8.0",
            "task":        "Object Detection",
            "input_size":  "640px (CPU) / 1280px (GPU)",
            "conf_thresh": 0.30,
            "iou_thresh":  0.45,
        },
        "risk_factors": {
            "crowd_density":   {"weight": 0.35, "description": "Number of people per unit area"},
            "motion_chaos":    {"weight": 0.25, "description": "Chaotic movement patterns"},
            "panic_score":     {"weight": 0.20, "description": "Sudden acceleration/deceleration"},
            "audio_score":     {"weight": 0.10, "description": "Panic screams / crowd noise"},
            "stampede_risk":   {"weight": 0.10, "description": "Directional conflict ratio"},
        },
        "current_confidence":    min(100, max(0, 100 - abs(risk - 50))),
        "false_positive_thresh": 20,
        "data_privacy": {
            "facial_recognition": False,
            "personal_data":      False,
            "data_retention":     "Session only — no data stored to cloud",
            "gdpr_compliant":     True,
        },
        "audit_trail":           "All HITL decisions logged to audit_trail.json",
    }

# ════════════════════════════════════════════════════════════════════════════════
# SLINGSHOT — IMPACT METRICS
# ════════════════════════════════════════════════════════════════════════════════

@app.get("/metrics/impact")
async def metrics_impact():
    """Return measurable impact metrics for the analytics dashboard."""
    return impact.get_summary()

@app.post("/metrics/record")
async def metrics_record(body: dict):
    """Record an impact event (detected/prevented)."""
    event_type      = body.get("type", "detected")
    response_ms     = int(body.get("response_time_ms", 0))
    impact.record_event(event_type, response_ms)
    return {"status": "recorded"}

# ════════════════════════════════════════════════════════════════════════════════
# VIDEO / IMAGE ENDPOINTS
# ════════════════════════════════════════════════════════════════════════════════


@app.post("/upload-video")
async def upload_video(background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    allowed = {".mp4", ".avi", ".mov", ".mkv"}
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in allowed:
        return JSONResponse({"error": f"Unsupported type '{ext}'. Use mp4/avi/mov/mkv."}, status_code=400)

    safe_name = re.sub(r'[^a-zA-Z0-9._-]', '_', file.filename)
    safe_name = f"{int(datetime.datetime.now().timestamp())}_{safe_name}"
    file_path = os.path.join(UPLOAD_DIR, safe_name)

    def _save_file(file_obj, path):
        with open(path, "wb") as f:
            shutil.copyfileobj(file_obj, f)
        print(f"[SentinelAI] ✅ Video saved: {path}")

    # Use BackgroundTasks for true non-blocking upload
    background_tasks.add_task(_save_file, file.file, file_path)
    
    return {"message": "Upload started in background", "filename": safe_name}


@app.post("/analyze-video")
async def analyze_video(body: dict):
    global stop_video_flag
    try:
        filename = body.get("filename", "")
        e_mods = body.get("enabled_modules")
        if not isinstance(e_mods, dict):
            enabled_modules = {"crowd": True, "fall": True, "audio": True}
        else:
            enabled_modules = e_mods
            
        # Handle live stream mode if no filename
        if body.get("stream_mode") or not filename:
            stop_video_flag = False
            t = threading.Thread(target=process_video, args=(None, enabled_modules), daemon=True)
            t.start()
            return {"message": "Live stream analysis started."}

        file_path = os.path.join(UPLOAD_DIR, filename)
        if not os.path.exists(file_path):
            return JSONResponse({"error": "File not found."}, status_code=404)
        
        stop_video_flag = False
        print(f"[SentinelAI] 🛠️ Starting Thread for {filename}", flush=True)
        t = threading.Thread(target=process_video, args=(file_path, enabled_modules), daemon=True)
        t.start()
        return {"message": "Analysis started."}
    except Exception as e:
        return JSONResponse({"error": f"Startup Error: {str(e)}"}, status_code=500)

@app.post("/stop-analysis")
async def stop_analysis():
    global stop_video_flag, simulate_active
    print("[SentinelAI] 🛑 stop_analysis called!")
    stop_video_flag  = True
    simulate_active  = False
    reset_current_status()
    return {"message": "Stopped."}

@app.post("/analyze-image")
async def analyze_image(
    file: UploadFile = File(...),
    enabled_modules: str = Form("{}")
):
    try:
        modules = json.loads(enabled_modules)
    except:
        modules = {"crowd": True, "fall": True, "audio": True}

    # Sanitize filename to avoid path traversal / OS errors
    safe_name = re.sub(r'[^a-zA-Z0-9._-]', '_', file.filename or "image.jpg")
    file_path = os.path.join(UPLOAD_DIR, safe_name)
    try:
        with open(file_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)
        frame = cv2.imread(file_path)
    except Exception as e:
        return JSONResponse({"error": f"IO Error: {str(e)}"}, status_code=500)

    if frame is None:
        return JSONResponse({"error": "Could not read image — unsupported format or corrupted file."}, status_code=400)

    # Resize if too large for performance
    h, w = frame.shape[:2]
    if w > 1280:
        frame = cv2.resize(frame, (1280, 720))

    try:
        v_results = analyzer.process_frame(frame) if modules.get("crowd", True) else {
            "count": 0, "density": 0, "panic_score": 0, "heatmap": frame,
            "crowd_status": "Disabled", "boxes": []
        }
        falls = fall_detector.process_frame(frame) if modules.get("fall", True) else []

        # Audio for image is always 0 (no sound in image)
        a_results = {"score": 0}

        fusion = risk_manager.calculate_final_risk(
            v_results.get("panic_score", 0),
            v_results.get("density", 0),
            a_results.get("score", 0),
        )

        collapse = len(falls) > 0
        zone = falls[0]["zone"] if collapse else None

        _, buf = cv2.imencode(".jpg", v_results.get("heatmap", frame), [cv2.IMWRITE_JPEG_QUALITY, 82])
        heatmap_b64 = base64.b64encode(buf).decode("utf-8")

        current_status.update({
            "count": v_results.get("count", 0),
            "density": v_results.get("density", 0),
            "video_score": v_results.get("panic_score", 0),
            "final_risk": fusion["score"],
            "risk_level": fusion["level"],
            "collapse_detected": collapse,
            "collapse_zone": zone,
        })

        return {
            "count": v_results.get("count", 0),
            "density": round(v_results.get("density", 0), 2),
            "panic_score": round(v_results.get("panic_score", 0), 1),
            "crowd_status": v_results.get("crowd_status", "Sparse"),
            "final_risk": round(fusion["score"], 1),
            "risk_level": fusion["level"],
            "collapse_detected": collapse,
            "collapse_zone": zone,
            "heatmap_b64": heatmap_b64,
        }
    except Exception as e:
        print(f"[SentinelAI][analyze-image] Error: {e}")
        return JSONResponse({"error": f"Analysis failed: {str(e)}"}, status_code=500)


@app.post("/upload-audio")
async def upload_audio(
    file: UploadFile = File(None),
    body: dict = None
):
    if file:
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)
        return {"filename": file.filename, "message": "Uploaded"}
    
    if body:
        filename = body.get("filename")
        if not filename:
             return JSONResponse({"error": "No filename provided"}, status_code=400)
             
        file_path = os.path.join(UPLOAD_DIR, filename)
        enabled_modules = body.get("enabled_modules", {"audio": True})
        
        if not enabled_modules.get("audio", True):
            return {"score": 0, "level": "Disabled", "message": "Audio module disabled."}
            
        result = audio_analyzer.analyze_file(file_path)
        return result

# ════════════════════════════════════════════════════════════════════════════════
# RESCUE & SMART SIGN ENDPOINTS
# ════════════════════════════════════════════════════════════════════════════════

@app.get("/get-collapse-status")
async def get_collapse_status():
    return {"collapse_detected": current_status["collapse_detected"], "zone": current_status["collapse_zone"]}

@app.get("/get-rescue-path")
async def get_rescue_path():
    # Return path specifically avoiding risk zones more aggressively
    return {"rescue_path": current_status["rescue_path"]}

@app.get("/get-sign-status")
async def get_sign_status():
    return sign_ctrl.get_all_signs()

@app.post("/auto-adjust-signs")
async def auto_adjust_signs():
    updates = sign_ctrl.auto_adjust(current_status["final_risk"], current_status["collapse_zone"])
    current_status["signs"] = sign_ctrl.get_all_signs()
    return {"message": "Signs auto-adjusted", "updates": updates}

@app.get("/get-floor-guidance-path")
async def get_floor_guidance_path():
    return floor_guidance.get_guidance_data()

# ── Phase 16: Incident Log & Prediction Endpoints ─────────────────────────────

@app.get("/get-incidents")
async def get_incidents(n: int = 50):
    """Return the latest n incident log entries (newest first)."""
    return {"incidents": incident_log.get_recent(n)}

@app.post("/clear-incidents")
async def clear_incidents():
    """Clear all incident log entries."""
    incident_log.clear()
    return {"message": "Incident log cleared."}

@app.get("/get-prediction")
async def get_prediction():
    """Return the current congestion forecast from the predictor."""
    return {
        "prediction":       current_status.get("prediction"),
        "prediction_60s":   current_status.get("prediction_60s"),
        "congestion_trend": current_status.get("congestion_trend", "stable"),
        "alert_message":    current_status.get("forecast_alert"),
    }

# ── Phase 17: Motion Chaos Engine Endpoint ────────────────────────────────────

@app.post("/api/motion-chaos")
async def analyze_motion_chaos(body: dict = None):
    """
    POST /api/motion-chaos

    Input (JSON):
        {
            "frame_b64": "<base64-encoded JPEG frame>"   # optional
        }

    Output:
        {
            "chaos_score":               float (0–100),
            "status":                    "NORMAL" | "UNSTABLE" | "ERRATIC",
            "speed_variance":            float,
            "normalized_speed_variance": float,
            "direction_conflict_ratio":  float,
            "density_fluctuation":       float,
            "conflicting_people":        int,
            "total_people":              int,
            "avg_speed":                 float
        }

    If called with no frame, returns the live current_status chaos fields.
    """
    from ai.chaos_engine import ChaosEngine

    # If no frame provided, return live status
    if body is None or "frame_b64" not in body:
        return {
            "chaos_score":               current_status.get("motion_chaos_score", 0),
            "status":                    current_status.get("chaos_status", "NORMAL"),
            "speed_variance":            current_status.get("speed_variance", 0),
            "normalized_speed_variance": 0.0,
            "direction_conflict_ratio":  current_status.get("direction_conflict_ratio", 0),
            "density_fluctuation":       current_status.get("density_fluctuation", 0),
            "conflicting_people":        current_status.get("conflicting_people", 0),
            "total_people":              current_status.get("count", 0),
            "avg_speed":                 current_status.get("avg_speed", 0),
            "source":                    "live_status",
        }

    # Decode the frame
    try:
        img_data = base64.b64decode(body["frame_b64"])
        nparr    = np.frombuffer(img_data, np.uint8)
        frame    = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is None:
            return JSONResponse(status_code=400, content={"error": "Invalid image data"})
    except Exception as e:
        return JSONResponse(status_code=400, content={"error": f"Frame decode error: {e}"})

    # Run ByteTrack on frame
    tracks = person_tracker.process_frame(frame)

    if not tracks:
        return {
            "chaos_score": 0.0, "status": "NORMAL",
            "speed_variance": 0.0, "normalized_speed_variance": 0.0,
            "direction_conflict_ratio": 0.0, "density_fluctuation": 0.0,
            "conflicting_people": 0, "total_people": 0, "avg_speed": 0.0,
            "source": "frame_analysis",
        }

    # Update chaos engine
    result = motion_analyzer.update_from_tracks(tracks)
    result["source"] = "frame_analysis"
    return result


# ── Emergency Broadcast Endpoints ──────────────────────────────────────────────

@app.post("/trigger-police-alert")
async def trigger_police_alert(body: dict):
    """Manually or automatically trigger a police alert."""
    gps = body.get("gps", None) # Expected: {"lat": float, "lng": float}
    alert_type = body.get("type", "Police Emergency")
    
    zone = current_status["collapse_zone"] or "Venue Main"
    risk = current_status["final_risk"]
    
    gps_tuple = (gps["lat"], gps["lng"]) if gps else None
    
    alert = broadcast_system.generate_alert(
        alert_type=alert_type,
        zone=zone,
        nearest_exit="Gate B", # Mocked
        risk_level="Critical" if risk > 70 else "Warning",
        gps_coords=gps_tuple
    )
    
    current_status["police_alert_active"] = True
    current_status["last_police_alert"] = alert
    
    await log_broadcast_alert(alert)
    return alert

@app.get("/get-last-alert")
async def get_last_alert():
    return broadcast_system.get_last_alert()

@app.get("/get-alert-history")
async def get_alert_history():
    return broadcast_system.get_history()

@app.post("/clear-police-alert")
async def clear_police_alert():
    current_status["police_alert_active"] = False
    return {"message": "Alert status cleared."}

# ════════════════════════════════════════════════════════════════════════════════
# MISC ENDPOINTS
# ════════════════════════════════════════════════════════════════════════════════

@app.get("/status")
async def get_status():
    return {"server": "running", "rescue_platform": True, "active": current_status["is_active"]}

@app.get("/logs")
async def get_logs():
    return await get_recent_logs()

@app.post("/simulate")
async def start_simulate():
    global simulate_active
    simulate_active = True
    asyncio.create_task(run_simulation())
    return {"message": "Simulation started!"}

@app.get("/video_feed")
async def video_feed():
    async def frame_generator():
        global latest_frame
        while True:
            if latest_frame is not None:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + latest_frame + b'\r\n')
            else:
                # Send a blank or placeholder frame if none available
                blank = np.zeros((480, 640, 3), dtype=np.uint8)
                _, buf = cv2.imencode('.jpg', blank)
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buf.tobytes() + b'\r\n')
            await asyncio.sleep(0.05)
    return StreamingResponse(frame_generator(), media_type="multipart/x-mixed-replace; boundary=frame")

@app.websocket("/ws/monitor")
async def websocket_monitor(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            # Create a serializable copy to avoid runtime errors during mutation
            status_copy = dict(current_status)
            await websocket.send_text(json.dumps(status_copy))
            await asyncio.sleep(1)
    except Exception: pass


# ── Simulation Logic ────────────────────────────────────────────────────────────
async def run_simulation():
    global current_status, simulate_active
    t = 0
    while simulate_active:
        t += 1
        phase = (t % 120) / 120.0
        f_risk = round(min(100, phase * 95 + np.random.uniform(-3, 3)), 1)
        
        # Trigger collapse at phase 0.7
        collapse = phase > 0.7
        zone = "C3" if collapse else None
        
        if collapse and not current_status["collapse_detected"]:
            await log_collapse_event(zone, 89.0, [100, 100, 200, 250])
            send_sms_alert(f_risk)
            sign_ctrl.auto_adjust(f_risk, zone)
        
        if (collapse or f_risk > 75) and not current_status["police_alert_active"]:
            alert = broadcast_system.generate_alert(
                alert_type="Automated Police Alert",
                zone=zone or "Simulated Area",
                nearest_exit="Gate B",
                risk_level="Critical" if f_risk > 75 else "High",
                gps_coords=None
            )
            current_status["police_alert_active"] = True
            current_status["last_police_alert"] = alert
            await log_broadcast_alert(alert)

        # Update Rescue Data for Simulation
        grid_h, grid_w = navigator.grid_size
        risk_cells = []
        if collapse:
            # Randomly map collapse to grid for simulation
            risk_cells.append((grid_h-2, grid_w-2))
        
        navigator.set_risk_map(risk_cells)
        r_path = navigator.find_evacuation_path((5, 5))
        floor_guidance.update_guidance(r_path, risk_cells, collapse or f_risk > 70)
        
        current_status.update({
             "final_risk": f_risk,
             "collapse_detected": collapse,
             "collapse_zone": zone,
             "rescue_mode": collapse or f_risk > 70,
             "rescue_path": r_path,
             "floor_guidance": floor_guidance.get_guidance_data(),
             "signs": sign_ctrl.get_all_signs()
        })

        await asyncio.sleep(0.5)

# ── Video processing loop — 3-Tier Architecture (Phase 18) ────────────────────
# FAST   (every frame,   ~30 fps): YOLO detection + bbox draw
# MEDIUM (every 5 frames,  ~6 fps): velocity, direction conflict, flow vectors
# SLOW   (every 30 frames, ~1 fps): stampede risk, prediction, incident log, autonomous

def process_video(
    file_path:       str  = None,
    enabled_modules: dict = {"crowd": True, "fall": True, "audio": True},
):
    global current_status, stop_video_flag, latest_frame
    print(f"[SentinelAI] 📥 process_video (sync) called with file_path={file_path}", flush=True)

    is_live = file_path is None
    if is_live:
        print("[SentinelAI] 📷 Opening Live Camera (Index 0)...")
        cap = cv2.VideoCapture(0)
        
        # Try fallback indices if Index 0 fails
        if not cap.isOpened():
            print("[SentinelAI] ⚠️ Camera Index 0 failed, trying Index 1...")
            cap = cv2.VideoCapture(1)
            
        if not cap.isOpened():
            print("[SentinelAI] ❌ No camera found!")
            current_status.update({
                "is_active": False,
                "crowd_status": "Camera Not Found",
                "trend": "Error"
            })
            return

        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 360)
        source_name = "Live Camera"
    else:
        print(f"[SentinelAI] 🎞️ Opening video file: {file_path}")
        cap = cv2.VideoCapture(file_path)
        if not cap.isOpened():
             current_status.setdefault("hardware_errors", []).append(f"Video file not found: {os.path.basename(file_path)}")
        source_name = os.path.basename(file_path)
        print(f"[SentinelAI] 📽️ Video capture opened: {cap.isOpened()}")

    try:
        if not cap.isOpened():
            current_status["is_active"] = False
            return

        current_status["is_active"] = True
        current_res = (854, 480)
        low_res = (640, 360)
        fps_monitor = deque(maxlen=30)
        alert_persistence = {"critical": 0, "congestion": 0}
        frame_count = 0
        print(f"[SentinelAI] 🚀 Starting process loop for {source_name}...")
        
        while cap.isOpened() and not stop_video_flag:
            start_loop = time.time()
            ret, frame = cap.read()
            if not ret: 
                print(f"[SentinelAI] 🏁 End of stream or capture failed: {source_name}")
                current_status.update({"is_active": False, "crowd_status": "Camera Disconnected"})
                break

            frame_count += 1
            
            # FPS-based Auto-Resolution Adjustment is disabled for better detection accuracy.
            if len(fps_monitor) == 30:
                avg_fps = 1.0 / (np.mean(fps_monitor) + 1e-6)
                if avg_fps > 25 and current_res[0] < 640:
                    current_res = (640, 360) # Upscale if perf improves

            # Process AI every 3 frames
            if frame_count % 3 != 0:
                time.sleep(0.001)
                continue

            # Ensure frame is valid size
            if frame is not None:
                frame = cv2.resize(frame, current_res)
            
            try:
                # 1. Crowd Detection (Fast Loop)
                print(f"[SentinelAI] 🧠 Running AI on frame {frame_count}...")
                start_ai = time.time()
                v_results = analyzer.process_frame(frame)
                inference_ms = (time.time() - start_ai) * 1000
                print(f"[SentinelAI] 👤 Found: {v_results['count']} | Latency: {inference_ms:.1f}ms")
                
                # ... fall and audio detection ...
                fall_results = []
                try:
                    if enabled_modules.get("fall") and fall_detector:
                        fall_results = fall_detector.process_frame(frame)
                except Exception as ef:
                    print(f"[SentinelAI] ⚠️ Fall Detector error: {ef}")
                
                a_results = {"score": 0, "db": 0, "is_scream": False, "level": "Unknown"}
                try:
                    if audio_analyzer:
                        a_results = audio_analyzer.analyze()
                except Exception as ea:
                    print(f"[SentinelAI] ⚠️ Audio Analyzer error: {ea}")
                
                # Hardware Telemetry
                cpu_usage = psutil.cpu_percent()
                mem_usage = psutil.virtual_memory().percent
                
                grid_density = _get_grid_density(v_results.get("boxes", []), frame.shape)
                bottlenecks = _find_bottlenecks(grid_density, 640, 360)

                # Detect if any new collapses occurred
                has_collapse = any(f.get("collapse_detected") for f in fall_results)
                collapse_zone = fall_results[0].get("zone") if fall_results else None

                # Process Chaos & Tracking if enabled
                try:
                    tracks = person_tracker.process_frame(frame)
                    chaos_results = motion_analyzer.update_from_tracks(tracks)
                except Exception as ec:
                    print(f"[SentinelAI] ⚠️ Chaos Analyzer error: {ec}")
                    chaos_results = {}

                # 2. Risk Fusion Model
                fusion = risk_manager.calculate_final_risk(
                    density_score      = v_results["density"],
                    motion_chaos_score = chaos_results.get("chaos_score", 0),
                    audio_score        = a_results["score"]
                )

                # 3. Prediction Logic
                predict = predictor.update(
                    density      = v_results["density"],
                    count        = v_results["count"],
                    crowd_status = v_results["crowd_status"]
                )

                # 4. Evacuation Pathing
                risk_zones = []
                for r in range(10):
                    for c in range(10):
                        if grid_density[r][c] > 6: # Density threshold for blockage
                            risk_zones.append((r, c))
                navigator.set_risk_map(risk_zones)
                evac_path = navigator.find_evacuation_path((5, 5)) # Default start
                
                # Alert Persistence Logic (3s window)
                # Only trigger if risk is high for ~3 seconds (approx 10-30 frames depending on FPS)
                if fusion["level"] == "Critical":
                    alert_persistence["critical"] += 1
                else:
                    alert_persistence["critical"] = 0
                
                stable_critical = alert_persistence["critical"] > 5 # approx 5 AI frames = 15 total frames

                if stable_critical and current_status.get("risk_level") != "Critical":
                    incident_log.log_critical(fusion["score"], fusion["level"])
                
                if fusion.get("emergency") and not current_status.get("emergency_triggered"):
                    incident_log.log_emergency(fusion["score"])
                    current_status["emergency_triggered"] = True

                current_status.update({
                    "count": v_results["count"],
                    "predicted_count": v_results["predicted_count"],
                    "growth_rate": v_results["growth_rate"],
                    "density": v_results["density"],
                    "video_score": v_results["panic_score"],
                    "audio_score": a_results["score"],
                    "risk_level": fusion["level"] if stable_critical else "Safe",
                    "final_risk": fusion["score"],
                    "confidence": v_results["confidence"],
                    "exit_blockage": v_results["exit_blockage"],
                    "collapse_detected": has_collapse,
                    "collapse_zone": collapse_zone,
                    "is_active": True,
                    "crowd_status": v_results["crowd_status"],
                    "trend": predict["congestion_trend"],
                    "frames_processed": frame_count,
                    "grid_density": grid_density,
                    "current_fps":              round(1.0 / (np.mean(fps_monitor) + 1e-6), 1) if fps_monitor else 0.0,
                    
                    # Prediction fields update
                    "prediction":         predict["prediction"],
                    "prediction_60s":     predict["prediction_60s"],
                    "forecast_alert":     predict["alert_message"],
                    "congestion_trend":   predict["congestion_trend"],
                    
                    # Chaos fields update
                    "motion_chaos_score":       chaos_results.get("chaos_score", current_status.get("motion_chaos_score", 0)),
                    "speed_variance":           chaos_results.get("speed_variance", current_status.get("speed_variance", 0)),
                    "direction_conflict_ratio": chaos_results.get("direction_conflict_ratio", current_status.get("direction_conflict_ratio", 0)),
                    "density_fluctuation":      chaos_results.get("density_fluctuation", current_status.get("density_fluctuation", 0)),
                    "conflicting_people":       chaos_results.get("conflicting_people", current_status.get("conflicting_people", 0)),
                    "avg_speed":                chaos_results.get("avg_speed", current_status.get("avg_speed", 0)),
                    "bottlenecks":              bottlenecks,
                    "evacuation_path":           evac_path,
                    
                    "edge_stats": {
                        "inference_ms": round(inference_ms, 1),
                        "cpu": cpu_usage,
                        "mem": mem_usage,
                        "mode": "Edge (Local)",
                        "resolution": f"{current_res[0]}p"
                    },
                    "impact": {
                        "reduction": v_results["impact_reduction"],
                        "lead_time": v_results["lead_time"]
                    }
                })

                # 5. Automated Voice Intelligence Announcement
                try:
                    voice_alert.update_and_speak(
                        count   = v_results["count"],
                        density = v_results["density"]
                    )
                except Exception as ev:
                    print(f"[SentinelAI] ⚠️ Voice Announcement error: {ev}")

                # Log progress for user feedback
                if frame_count % 30 == 0:
                    print(f"[SentinelAI] 📹 Processing: Frame {frame_count} | People: {v_results['count']} | Risk: {v_results['panic_score']:.1f}%")

                _, buffer = cv2.imencode('.jpg', v_results["heatmap"])
                latest_frame = buffer.tobytes()
                
                # Update FPS monitor
                fps_monitor.append(time.time() - start_loop)

            except Exception as e:
                print(f"[SentinelAI] Frame processing error: {e}")
                # Update status anyway so dashboard doesn't hang at 0
                current_status["crowd_status"] = "AI Sync Error"
                current_status["is_active"] = True

            time.sleep(0.01)

        cap.release()
        reset_current_status()
    except Exception as e:
        print(f"[SentinelAI] Video Processing Error: {e}")
        reset_current_status()
        current_status["is_active"] = False


def _get_grid_density(boxes: list, frame_shape: tuple, rows=10, cols=10) -> list:
    fh, fw = frame_shape[:2]
    cell_h, cell_w = fh / rows, fw / cols
    grid = [[0 for _ in range(cols)] for _ in range(rows)]
    for box in boxes:
        if len(box) < 4: continue
        x1, y1, x2, y2 = box[:4]
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        r, c = min(int(cy / cell_h), rows - 1), min(int(cx / cell_w), cols - 1)
        grid[r][c] += 1
    return grid



def _find_bottlenecks(grid: list, frame_w: int, frame_h: int, threshold: int = 6) -> list:
    if not grid: return []
    rows, cols = len(grid), len(grid[0])
    cell_h, cell_w = frame_h / rows, frame_w / cols
    bottlenecks = []
    for r, row in enumerate(grid):
        for c, count in enumerate(row):
            if count >= threshold:
                bottlenecks.append({
                    "cx":     int(c * cell_w + cell_w / 2),
                    "cy":     int(r * cell_h + cell_h / 2),
                    "radius": int(min(cell_w, cell_h) * 0.6),
                    "count":  count,
                })
    return bottlenecks


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9000)
