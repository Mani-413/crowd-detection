# SentinelAI – Multi-Modal Predictive Crowd Intelligence

An advanced early-warning system that fuses Computer Vision (CV) and Acoustic Intelligence to predict crowd panic and manage smart evacuations.

## 🚀 Key Upgrades
- **Multi-Modal Risk Fusion**: Weighted analysis of Video Density (30%), Movement Anomaly (50%), and Audio Panic (20%).
- **Acoustic Intelligence**: Real-time microphone processing for scream detection and volume spikes.
- **Smart Evacuation Path**: A* pathfinding algorithm that dynamically avoids high-risk zones to find the safest route to exits.
- **Enhanced Monitoring**: Ultra-responsive dark dashboard with real-time waveform and pathfinding overlays.
- **Emergency Broadcast System**: Automatic and manual Police/Medical alert dispatch with dual GPS & Zone-based location sharing (Google Maps integration).
- **Survival Guidance**: Animated floor LED paths and smart directional signage for rapid evacuation.

## 🏗️ System Architecture
- **Vision Core**: Python, YOLOv8.
- **Audio Core**: Librosa, Sounddevice, FFT-based Scream Analysis.
- **Fusion Engine**: Weighted Linear Combination Model.
- **Navigation**: A* Grid-Based Pathfinding.

## 📁 Project Structure
```
/crowd-panic-predictor
  /backend
    /ai              # YOLOv8 and Crowd Analyzer logic
    /utils           # DB and logger utilities
    main.py          # FastAPI application
    requirements.txt # Python dependencies
  /frontend          # React + Vite project
    /src
      /components    # Dashboard and UI components
      App.jsx
  README.md
```

## 🛠️ Setup Instructions

### Backend Setup
1. Navigate to `backend` folder:
   ```bash
   cd backend
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the server:
   ```bash
   python main.py
   ```

### Frontend Setup
1. Navigate to `frontend` folder:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Run the development server:
   ```bash
   npm run dev
   ```

## 🧠 AI Model Explanation
The system uses YOLOv8 to detect individuals in each frame. The density is calculated by dividing the total count by the normalized frame area. Panic probability is a derived score (simulated LSTM logic) that considers density peaks and movement rapidness.

## ⚠️ Disclaimer
This is a prototype system designed for demonstration and educational purposes in disaster prevention research.
