# 🚦 Indian Traffic Signal & Sign Recognition System
> **Fifth Semester Mini Project** • **Department of Computer Science & Engineering**  
> *Developed using Classical Machine Learning (No Deep Learning / No CNN)*

[![CI](https://github.com/pratik2716/traffic-signal-recognition/actions/workflows/ci.yml/badge.svg)](https://github.com/pratik2716/traffic-signal-recognition/actions/workflows/ci.yml)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/License-CC%20BY--NC%204.0-lightgrey.svg)](LICENSE)

---

## 📌 Project Overview

This project implements an end-to-end **Intelligent Traffic Signal & Sign Recognition System** specifically designed for Indian traffic scenarios. In compliance with rigorous academic requirements, this project is built entirely on **Classical Machine Learning (ML)** algorithms rather than black-box Deep Learning / CNN architectures.

The system features:
1. **Classical Feature Engineering**:
   - **Histogram of Oriented Gradients (HOG)**: Captures directional edge orientations, contours, and symbol geometry ($1,764$ dimensions).
   - **Color Histograms & Vertical Spatial Zones (HSV)**: Detects signal light colors (Red, Amber, Green) and sign backgrounds ($41$ dimensions).
   - **Local Binary Patterns (LBP)**: Captures surface texture patterns ($10$ dimensions).
   - **Total Feature Vector**: $1,815$ dimensions normalized via `StandardScaler`.
2. **Machine Learning Classifiers**:
   - **Random Forest Classifier**: $94.44\%$ test accuracy ($0.13\text{ ms}$ latency).
   - **Support Vector Machine (RBF Kernel)**: $93.40\%$ test accuracy ($1.16\text{ ms}$ latency).
   - **K-Nearest Neighbors ($k=5$)**: $76.74\%$ test accuracy.
3. **Public User Dashboard**:
   - Modern glassmorphism UI with real-time Explainable AI (XAI) feature visualizer.
   - 1-click test gallery of preloaded Indian traffic signals and signs.
   - Drag-and-drop file upload & live webcam frame capture.
   - **Strict Privacy/Security Design**: Zero admin buttons and zero login buttons on the public website.
4. **Secret Admin Command Center**:
   - Accessible **strictly by direct URL path**: `http://localhost:5000/admin` or `http://localhost:5000/admin/login`.
   - **Data Oversight**: Complete prediction audit trail, analytical KPI cards, CSV export, and confusion matrix diagnostics.
   - **Signal Handling & Control**: Real-time 4-way junction controller with manual override capabilities (Force North-South Green, Force East-West Green, All-Red Emergency Halt, Pedestrian Walk Phase, and Green Cycle Duration tuning).

---

## 🗂️ Dataset & Citation

This project utilizes real Indian road background textures and scene distributions from the **Indian Traffic Dataset (ITD)** created by TEG, Indian Institute of Technology Roorkee (IIT Roorkee):
- **GitHub Repository**: [teg-iitr/ITD-Indian-traffic-dataset](https://github.com/teg-iitr/ITD-Indian-traffic-dataset)
- **License**: [Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)](https://github.com/teg-iitr/ITD-Indian-traffic-dataset/blob/main/LICENSE)

### Citation
```bibtex
@inproceedings{agarwal2024itd,
  author={Agarwal, Amit and Thombre, Anurag and Kedia, Kabir and Ghosh, Indrajit},
  title={ITD: Indian Traffic Dataset for Intelligent Transportation Systems},
  booktitle={16th International Conference on COMmunication Systems & NETworkS (COMSNETS)},
  year={2024},
  doi={10.1109/COMSNETS59351.2024.10427394}
}
```

---

## 🏗️ Project Architecture

```
Traffic Signal Recognition/
├── app.py                      # Main Flask application & routing
├── database.py                 # SQLite database layer & schema initialization
├── requirements.txt            # Python dependencies
├── README.md                   # Documentation & specifications
├── itd_repo/                   # Cloned ITD repository & road textures
├── ml_pipeline/                # Machine learning modules
│   ├── __init__.py
│   ├── feature_extractor.py    # HOG + HSV Color + LBP feature extraction
│   ├── dataset_generator.py    # Synthetic & augmented Indian dataset generator
│   ├── model_trainer.py        # ML training, evaluation & confusion matrix
│   └── predictor.py            # Fast inference & explainability engine
├── templates/
│   ├── index.html              # Public user dashboard (No login/admin buttons)
│   ├── admin_login.html        # Protected Admin login portal
│   └── admin_dashboard.html    # Full Admin control room & signal handler
├── static/
│   ├── css/style.css           # Glassmorphism dark cyberpunk stylesheet
│   └── js/
│       ├── main.js             # Public dashboard logic & webcam handler
│       └── admin.js            # Admin signal handler & logs management
├── models/                     # Serialized classical ML artifacts
│   ├── random_forest_model.joblib
│   ├── svm_model.joblib
│   ├── knn_model.joblib
│   ├── scaler.joblib
│   ├── label_encoder.joblib
│   ├── class_names.json
│   ├── class_metadata.json
│   └── confusion_matrix.png
└── data/
    ├── dataset/                # 1,440 augmented training images (12 classes)
    ├── samples/                # Preloaded test gallery previews
    └── uploads/                # User uploaded test images
```

---

## 🚦 Supported Classes

| # | Class Name | Category | Primary Meaning & Regulatory Action |
|---|------------|----------|-------------------------------------|
| 1 | `Red_Signal` | Signal | 🛑 Traffic Light Red — STOP IMMEDIATELY |
| 2 | `Yellow_Signal` | Signal | ⚠️ Traffic Light Amber — CAUTION / PREPARE TO STOP |
| 3 | `Green_Signal` | Signal | 🟢 Traffic Light Green — PROCEED WITH CAUTION |
| 4 | `Pedestrian_Signal_Stop` | Signal | 🛑 Pedestrian Halt — Do not cross roadway |
| 5 | `Pedestrian_Signal_Walk` | Signal | 🚶 Pedestrian Walk — Safe crosswalk phase |
| 6 | `Stop_Sign` | Mandatory Sign | 🛑 Mandatory Stop — Halt before stop line |
| 7 | `Give_Way` | Mandatory Sign | ⚠️ Yield / Give Way to traffic on main road |
| 8 | `Speed_Limit_40` | Regulatory Sign | 🚗 Speed Limit 40 km/h (Urban Corridors) |
| 9 | `Speed_Limit_60` | Regulatory Sign | 🚗 Speed Limit 60 km/h (Bypass / Arterial) |
| 10 | `Pedestrian_Crossing` | Cautionary Sign | 🚶 Pedestrian Crossing Ahead — Reduce speed |
| 11 | `No_Entry` | Prohibitory Sign | ⛔ No Entry — Prohibited direction |
| 12 | `Turn_Right_Mandatory` | Mandatory Sign | ➡️ Mandatory Right Turn |

---

## 🚀 Installation & Running Guide

### 1. Prerequisites
Ensure Python 3.10+ is installed on your computer.

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. (Optional) Re-generate Dataset & Re-train Models
The models and dataset are pre-generated and ready to run. If you wish to re-train from scratch:
```bash
python ml_pipeline/dataset_generator.py
python ml_pipeline/model_trainer.py
```

### 4. Start the Web Server
```bash
python app.py
```
*(By default, the server runs on **Port 5050** to avoid conflicts with other local projects on port 5000. You can also specify any custom port using `python app.py --port 5050` or setting the `PORT` environment variable).*

### 5. Accessing the Application

- **Public Dashboard**: Open your web browser and visit:  
  `http://127.0.0.1:5050/`  
  *(Notice: No admin button or user login button is present on the interface).*
  - **📁 Upload Image**: Drag & drop road sign or traffic signal photos.
  - **📷 Live Camera**: Use mobile or desktop webcam with camera rotation toggle.
  - **🎬 Demo Dashcam**: Frame-by-frame analysis of real traffic video footage.
  - **🖼️ Indian Test Gallery**: Instant 1-click evaluation of real Bangalore road scenes and signal prototypes.
  - **🔊 Audio Alert (ADAS)**: Synthesized driver chimes and voice alerts upon recognizing signals and signs.

- **Admin Control Room**: Directly navigate in your URL bar to:  
  `http://127.0.0.1:5050/admin`  
  - **Username**: `admin`
  - **Password**: `admin`

---

## 📊 Model Performance Benchmarks

Evaluated on $288$ held-out test samples across $12$ classes:

| Model Architecture | Test Accuracy | Macro F1 | Weighted F1 | Inference Latency |
|--------------------|---------------|----------|-------------|-------------------|
| **Random Forest (150 trees)** | **94.44%** | **0.945** | **0.944** | **0.13 ms / sample** |
| **Support Vector Machine (RBF)** | **93.40%** | **0.935** | **0.934** | **1.16 ms / sample** |
| **K-Nearest Neighbors ($k=5$)** | **76.74%** | **0.781** | **0.772** | **6.20 ms / sample** |

---

## 🛡️ License
Released for academic and research purposes under the [Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0)](LICENSE) license.
