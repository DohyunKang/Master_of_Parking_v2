# 🅿️ Smart Parking Management System v2
### *주차의 달인 — AI-Powered Parking for Small Residential Complexes*

> Full-stack web application combining real-time computer vision, Bayesian ML exit-time prediction,
> and an explainable 4-layer recommendation engine — built for villa-scale parking lots.

[![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)](https://python.org)
[![Django](https://img.shields.io/badge/Django-5.x-green?logo=django)](https://djangoproject.com)
[![React](https://img.shields.io/badge/React-18-61DAFB?logo=react)](https://reactjs.org)
[![YOLOv8](https://img.shields.io/badge/YOLOv8-Ultralytics-purple)](https://ultralytics.com)
[![License](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

---

## 🏆 Awards

| Award | Organization | Year |
|---|---|---|
| **Excellence Award** — Academic Paper | ACK 2024 (한국정보처리학회) | 2024 |
| **Selected** — ICT Mentoring Contest | 한이음 ICT Mentoring (과학기술정보통신부) | 2024 |

---

## 📌 Overview

Traditional villa parking lots suffer from three core problems:

- 🔴 **No vacancy info** — residents don't know which spaces are free
- 🚗 **Blocking issues** — cars parked in the wrong spot block others from leaving
- ⏱️ **Unpredictable exit times** — no way to know when a space will open up

This system solves all three using a **4-layer hybrid AI scoring engine** combined with **real-time computer vision**.

```
┌─────────────────────┐    polling     ┌──────────────────────┐
│   React Frontend    │ ─────────────▶│   Django Backend     │
│  (Vite · Tailwind)  │ ◀──────────── │  (REST + GP 예측)     │
└─────────────────────┘                └──────────────────────┘
                                                 │
                                      (DEMO_MODE=True)
                                                 ▼
                                       ┌──────────────────┐
                                       │   Mock Camera    │
                                       │   Frame Loop     │
                                       └──────────────────┘
```

---

## 🚀 Quick Start (Local, no Docker)

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

python manage.py migrate
python manage.py seed_demo          # 4 weeks of training data + 6 demo residents
python manage.py runserver          # → http://localhost:8000
```

### Frontend (separate terminal)
```bash
cd frontend
npm install
npm run dev                         # → http://localhost:5173
```

Open `http://localhost:5173` in your browser.

| Role | Username | Password |
|---|---|---|
| Admin | `admin` | `admin1234` |
| Resident | `resident1` ~ `resident6` | `demo1234` |

---

## 🐳 Docker (Full Stack)

```bash
docker compose up --build
```

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`

`RUN_SEED=1` is set by default — demo data is seeded automatically on first run.

---

## ✨ Features

| Feature | Description |
|---|---|
| **AI Dashboard** | Real-time parking grid + recommendation panel + score breakdown |
| **Demo Controller** | Manual / auto scenario stepping without physical hardware |
| **Computer Vision** | YOLOv8 detection + EasyOCR + fuzzy matching pipeline |
| **Community** | Notices (admin-only), free board with comments |
| **Real-time Chat** | Polling-based chat (1.5s interval) |
| **Nearby Parking** | Google Maps API integration |
| **My Page** | Profile editing + weekday exit time scheduling |
| **i18n** | Korean / Japanese / English — auto-switch by country on signup |
| **Mobile** | Fully responsive — accessible from any device on the same WiFi |

---

## 🧠 AI System — Design Decisions & Retrospective

### Exit Time Prediction: RL → Gaussian Process

**Why we changed** — With only ~168 episodes (6 cars × 4 weeks), the Q-table remained too sparse for stable RL convergence.

**Solution** — `GaussianProcessRegressor` (RBF + WhiteKernel):
- Input: `[weekday sin/cos, hour sin/cos]` (cyclical encoding)
- Output: predicted parking duration (minutes) + **standard deviation (uncertainty)**
- Advantage: robust on small datasets, provides native confidence intervals

```python
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF

gp = GaussianProcessRegressor(kernel=RBF(length_scale=1.0), n_restarts_optimizer=5)
gp.fit(X_train, y_train)

# Prediction + uncertainty in one call
y_pred, sigma = gp.predict(X_test, return_std=True)
```

Original RL pseudocode is preserved in the docstring of `backend/parking_status/bayesian_predictor.py`.

---

### Recommendation Engine: Single Frequency → 4-Layer Hybrid

**Problem** — Original used simple frequency + weekday weighting, always recommending the same pattern for all users with no explainability.

**Solution** — Weighted sum of 4 independent scoring layers:

| Layer | Meaning | Data Source |
|---|---|---|
| **Spatial Value** | Entrance proximity + corner + visibility | Hardcoded layout |
| **Personal Pattern** | Per-vehicle historical preference (exponential decay) | ParkingHistory |
| **Neighbor Exit** | Adjacent car about-to-leave probability | GP prediction reused |
| **Blocking Risk** | Aisle blocking / hard-to-exit penalty | Layout definition |

```
final = 0.30·Spatial + 0.40·Personal + 0.20·Neighbor − 0.30·Blocking
```

Each layer score is exposed directly in the UI → **Explainable AI (XAI)**.
Weights are tunable via Bayesian optimization as user feedback accumulates.

Code: `backend/parking_status/recommender.py`

---

### OCR Error Correction: Fuzzy Matching

Direct string comparison fails when OCR misreads characters due to lighting or angle.

```python
from difflib import get_close_matches

def fuzzy_match_plate(ocr_text, db_plates):
    matches = get_close_matches(ocr_text, db_plates, n=1, cutoff=0.7)
    return matches[0] if matches else None
```

Cutoff `0.7` was determined experimentally:
- `< 0.5` → false positives (wrong plate matched)
- `> 0.9` → false negatives (OCR errors not corrected)
- **`0.7` → optimal precision-recall balance**

Code: `backend/parking_status/grayscale.py` (preprocessing) + `preprocess_frames.py`

---

## 🎭 Demo Mode

In production, an external camera client (YOLOv8 + EasyOCR) pushes recognition results to `POST /api/parking/update_parking_data/`.

In demo mode, **the same data flow runs without any hardware**:

1. `parking_status/mock_camera.py` background thread
2. Loops through PNG sequence in `backend/demo_assets/frames/`
3. Updates `ParkingSpace` state according to `SCENARIO_STEPS`
4. Frontend demo panel supports **AUTO / MANUAL mode + step navigation**

Original camera connection code is preserved as comments in the same file.

To re-run analysis on new images:
```bash
cd backend
python preprocess_frames.py   # regenerates demo_assets/frame_results/
```

---

## 📡 Key API Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/api/parking/state/` | Full state — grid + recommendation + stats |
| GET | `/api/parking/current-frame/` | Current camera frame URL |
| POST | `/api/parking/demo/step/` | Advance scenario one step |
| POST | `/api/parking/demo/reset/` | Reset demo to initial state |
| POST | `/api/parking/demo/mode/` | Switch AUTO / MANUAL |
| POST | `/api/accounts/login/` | Login by username or car number |
| POST | `/api/timeset/upsert/` | Save weekday exit times |
| POST | `/api/parking/update_parking_data/` | (Legacy) External camera → backend |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | React 18, Vite, Tailwind CSS, Recharts, i18next |
| **Backend** | Django 5.x, Django REST Framework, django-cors-headers |
| **AI / ML** | Gaussian Process (scikit-learn) |
| **Vision** | YOLOv8 (Ultralytics), EasyOCR, OpenCV, difflib |
| **Database** | SQLite (dev) / PostgreSQL (prod via `DATABASE_URL`) |
| **Maps** | Google Maps JavaScript API |
| **Deploy** | Docker, AWS EC2 / Azure App Service |

---

## 📁 Project Structure

```
parking_v2/
├── backend/
│   ├── config/                    # settings, urls, wsgi
│   ├── accounts/                  # User auth + profile
│   ├── timeset/                   # Weekday exit time scheduling
│   ├── community/                 # Notices + board + comments
│   ├── chat/                      # Real-time polling chat
│   ├── parking_status/            # ★ Core domain
│   │   ├── models.py
│   │   ├── views.py               # REST API
│   │   ├── bayesian_predictor.py  # Gaussian Process exit prediction
│   │   ├── recommender.py         # 4-Layer scoring engine
│   │   ├── grayscale.py           # Vision preprocessing
│   │   ├── mock_camera.py         # Demo simulation engine
│   │   └── management/commands/
│   │       └── seed_demo.py       # Demo data seeder
│   ├── demo_assets/
│   │   ├── frames/                # Camera frame sequence (PNG)
│   │   └── frame_results/         # YOLO+OCR analysis JSON
│   ├── preprocess_frames.py       # Re-run analysis on new images
│   ├── best.pt                    # Trained YOLOv8 model
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── components/            # Header, Dashboard, MyPage...
│   │   └── i18n/                  # ko.js / ja.js / en.js
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml
└── README.md
```

---

## 🌍 Deployment

### AWS EC2 / Any Linux Server
```bash
docker compose up --build -d
```

### Azure App Service (Linux, Python 3.11)
1. Create App Service → Runtime: `Python 3.11`
2. Startup command: `bash startup.sh`
3. Add environment variables from `.env.example`
4. Connect GitHub repo → enable Actions
5. `git push origin main` → auto deploy

### Required Environment Variables (Production)
```env
DJANGO_SECRET_KEY=<openssl rand -hex 32>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=your-domain.com
DATABASE_URL=postgres://...
CORS_ALLOWED_ORIGINS=https://your-frontend.com
VITE_GOOGLE_MAPS_API_KEY=your-key
```

See [`backend/.env.example`](backend/.env.example) for full list.

---

## 📊 Stats

| Metric | Value |
|---|---|
| Pre-analyzed frames | 296 |
| Supported languages | 3 (Korean · Japanese · English) |
| AI scoring layers | 4 |
| Awards | 2 (ACK Excellence + ICT Selected) |
| Deploy status | Docker ready (AWS EC2 / Azure) |

---

## 📄 Credits

This project is an improved successor to the 2024 한이음 ICT Mentoring project.

Original paper: *「빌라 주차 관리 시스템에 관한 연구」* — Incheon National University, 2024.

**Author:** Kang Do-Hyun — Dept. of Information & Telecommunication Engineering, Incheon National University

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

> *"Parking is not a space problem — it's an optimization problem considering time and neighbors."*