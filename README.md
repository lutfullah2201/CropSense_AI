# CropSense AI

**AI-powered Crop Recommendation and Prediction System** — a production-ready
Streamlit application with a real machine-learning pipeline, MongoDB Atlas
persistence, user authentication, weather integration, prediction history,
crop & fertilizer guides and professional PDF reports.

---

## Overview

CropSense AI recommends the most suitable crop from soil and climate readings
(Nitrogen, Phosphorus, Potassium, temperature, humidity, soil pH and rainfall).
Predictions come from a real, retrained scikit-learn model — no hard-coded
outputs, no fake data. Every prediction is stored per-user and can be exported
as a branded PDF report.

---

## Features

| Area | What it does |
| --- | --- |
| Authentication | Register / sign in / reset password, bcrypt hashing, protected pages, per-user data isolation |
| Dashboard | Real user statistics, distribution / activity / seasonal charts, recent activity |
| Crop prediction | Validated input form, real model inference, confidence + alternatives, out-of-range warnings |
| Weather | Open-Meteo current conditions, 5-day forecast and agricultural context with graceful fallback |
| Location | Indian state/district selection, geocoding, location-aware weather |
| History | Search, crop/location/date filters, sorting, pagination, detail view, delete with confirmation |
| Crop guide | 24 crops with soil, climate, water, season, duration, guidance, problems and harvesting |
| Fertilizer guide | Nitrogen, phosphorus, potassium, pH, organic matter, application principles and safety warnings |
| Reports | Professional PDF (branding, tables, page numbers, footer, disclaimer), download and delete |
| Database | MongoDB Atlas with unique indexes; local JSON fallback when Atlas is unreachable |

---

## Technologies

- **Python 3.11 / 3.12**
- **Streamlit** 1.57 (UI)
- **scikit-learn** 1.3.2 (RandomForest / ExtraTrees / DecisionTree / GradientBoosting)
- **pandas / numpy** (data), **Plotly** (charts)
- **MongoDB Atlas + PyMongo** (primary database)
- **ReportLab** (PDF), **bcrypt** (password hashing), **Requests** (Open-Meteo)
- **pytest** (automated tests)

---

## Folder structure

```text
crop_prediction/
├── app.py                     # Entry point: auth gate, sidebar, routing
├── requirements.txt
├── README.md
├── .env.example               # Template (copy to .env)
├── .gitignore
├── Procfile                   # Deployment start command
├── config/
│   └── settings.py            # Env loading, paths, configuration
├── data/
│   └── datasets/
│       └── crop_recommendation_dataset.csv
├── models/
│   ├── trained_model/
│   │   └── crop_model.pkl     # Canonical trained model
│   └── model_metadata.json    # Version, metrics, feature contract
├── src/
│   ├── authentication/        # security.py, auth.py
│   ├── database/              # mongo.py, local_store.py, repository.py
│   ├── prediction/            # pipeline.py (schema), service.py
│   ├── weather/               # service.py (Open-Meteo)
│   ├── recommendations/       # guides.py (crop + fertilizer)
│   ├── reports/               # pdf_report.py
│   └── utilities/             # logger.py, validators.py
├── views/                     # dashboard, crop_prediction, weather, history,
│                              # crop_guide, fertilizer_guide, reports,
│                              # profile, settings, auth, result, components
├── assets/css/styles.css      # Theme
├── scripts/
│   ├── train_model.py
│   ├── initialize_database.py
│   └── generate_dataset.py
└── tests/                     # pytest suite
```

---

## Installation (Windows)

Python 3.11 or 3.12 is recommended.

```bat
cd "E:\Memory 2\crop_prediction"

python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## Configure MongoDB Atlas

1. In MongoDB Atlas, create a database user and rotate its password.
2. Allow your IP address under **Network Access**.
3. Copy the environment template and edit it:

```bat
copy .env.example .env
```

4. Open `.env` and set your connection string:

```env
MONGODB_URI=mongodb+srv://lutfullah711_db_user:<YOUR_ROTATED_PASSWORD>@cluster0.qkjw7ya.mongodb.net/cropsense_ai?retryWrites=true&w=majority
DATABASE_NAME=cropsense_ai
```

> **Never commit `.env`.** It is already in `.gitignore` and is excluded from the
> delivery ZIP. The password is only read from the environment at runtime.

If `MONGODB_URI` is missing or Atlas cannot be reached, the app automatically
uses a local JSON fallback store (`storage/local_store.json`) and shows a clear
warning banner, so every feature keeps working offline.

---

## Initialise the database

```bat
python scripts\initialize_database.py
```

This connects to MongoDB Atlas, creates the `users`, `predictions`, `reports`
and `user_preferences` collections and ensures the unique indexes
(`username`, `email`) plus lookup indexes.

---

## Train the model (optional — a trained model is included)

```bat
python scripts\train_model.py
```

The script compares RandomForest, ExtraTrees, DecisionTree and GradientBoosting
using a stratified train/test split and 5-fold cross-validation, selects the
best model by cross-validated accuracy, writes `models/trained_model/crop_model.pkl`
and documents metrics + the feature contract in `models/model_metadata.json`.

**Feature contract (must never change silently):** `N, P, K, temperature,
humidity, ph, rainfall` — defined once in `src/prediction/pipeline.py` and shared
by training and inference.

---

## Run the application

```bat
streamlit run app.py
```

Then open <http://localhost:8501> and register an account.

---

## Testing

```bat
python -m pytest tests -q
```

Tests run against the local fallback store, so no live database credentials are
required. Coverage includes: app startup, model loading, feature-schema
consistency, valid/invalid predictions, registration, login, duplicate and
invalid credentials, password hashing, logout/protected access, database CRUD,
user data isolation, PDF generation and report retrieval.

> **Live MongoDB Atlas verification** requires real credentials in `.env` and is
> performed manually with `python scripts\initialize_database.py` followed by a
> registration + prediction in the running app.

---

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `Trained model not found` | Run `python scripts\train_model.py` |
| Model / app version mismatch warning | Retrain: `python scripts\train_model.py` |
| `MongoDB unavailable ... local fallback` | Check `.env` `MONGODB_URI`, Atlas network access and that the password was rotated |
| Weather shows "service unavailable" | Internet/firewall issue — prediction still works |
| PDF report missing | Ensure the process can write to `storage/reports/` |
| Port already in use | `streamlit run app.py --server.port 8502` |

---

## Deployment

The included `Procfile` starts the app on a platform-provided port:

```text
web: streamlit run app.py --server.address 0.0.0.0 --server.port $PORT
```

Set the environment variables (`MONGODB_URI`, `DATABASE_NAME`, `SESSION_SECRET`)
in your hosting dashboard and never bake secrets into the image.

---

## Security notes

- Passwords are hashed with **bcrypt** and never stored or logged in plain text.
- All configuration and secrets come from environment variables (`.env`).
- Every database query is scoped to the authenticated `user_id`; one user can
  never read, modify or delete another user's profile, predictions or reports.
- Uniqueness is enforced at the database level for usernames and emails.
- Errors are logged to `logs/cropsense.log`; users see friendly messages only.

---

## Project cleanup / retired artifacts

Earlier development files (five inconsistent `.pkl` models trained on a
different feature set, a legacy single-file app, an outdated notebook, duplicate
datasets and throwaway scripts) were **understood and retired** into the
`legacy/` folder rather than deleted. They are excluded from the delivery ZIP
because they are superseded by the canonical pipeline in `src/` and the retrained
`models/trained_model/crop_model.pkl`.

---

## Disclaimer

Recommendations are generated by a machine-learning model. Confidence scores are
not calibrated and do not guarantee yield or profitability. Always combine this
guidance with local soil testing and your agricultural extension service. The
fertilizer guide is educational and does not calculate dosages.
