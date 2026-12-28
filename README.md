# 🌐 TraceRoute

**Impossible travel detection and suspicious login monitoring for organisational IT security teams.**

**Live demo:** https://traceroute.vercel.app/

If an account logs in from Mumbai and then from London sooner than anyone could travel between them, TraceRoute raises an alert. It is a risk signal, not proof of compromise.

## Features

- **Impossible travel detection** using Haversine distance and required travel speed
- **Machine learning risk score** (experimental Random Forest) on each alert
- **Dashboard** with alerts, login activity and a Leaflet map
- **Investigation Centre** with AI explanations (Groq) and a rule-based fallback
- **Simulation Lab** to add test logins

## How it works

1. A login is recorded and its IP address is located (ipapi.co).
2. It is compared with the same user's previous login.
3. If the distance is at least 100 km and the required speed is above 900 km/h, an alert is raised.
4. The model adds a risk score based on how unusual the login looks.
5. Groq explains the alert in plain English.

| Required speed | Risk level |
|---|---|
| Above 900 to 1,500 km/h | Medium |
| Above 1,500 to 5,000 km/h | High |
| Above 5,000 km/h | Critical |

## Tech stack

| Part | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite |
| Machine learning | scikit-learn, pandas |
| Frontend | HTML, CSS, JavaScript, Leaflet, OpenStreetMap |
| Services | ipapi.co, Groq |
| Hosting | Vercel |

## Project structure

```
backend/
  app/        API, detection rules, geolocation, scoring, AI explanations
  ml/         preprocessing, features, training and the saved model
  tests/      detection tests
frontend/
  index.html  dashboard
index.py      Vercel entry point
```

## Run it locally (Windows PowerShell)

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m app.seed
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000

`python -m app.seed` deletes existing login records and loads demo data.

For AI explanations, create a `.env` file containing `GROQ_API_KEY=your_key`. Without it, a rule-based explanation is shown.

To run the tests: `pip install pytest`, then `python -m pytest`.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service status |
| GET | `/logins` | All login events |
| POST | `/logins` | Add a login |
| GET | `/alerts` | Impossible travel alerts |
| GET | `/alerts/explain` | AI explanation for one alert (`username`, `to_time`) |

## Machine learning

The model was trained on a sample of the Login Data Set for Risk-Based Authentication: 348,999 logins from 86,521 users, including 141 account takeovers. The sample keeps every user with a takeover, so takeovers are over-represented compared with the full data.

Main signals: how rare the network (ASN), country and browser are.

| Random Forest evaluation | PR-AUC |
|---|---|
| 5-fold cross-validation, grouped by user | 0.62 |
| Train on older logins, test on newer (8 takeovers in test) | 0.37 |

In cross-validation, the riskiest 1% of logins contained 86.5% of takeovers, with 3.5% precision.

To retrain, download the dataset, update the data paths in `backend/ml`, then run `preprocessing.py`, `train.py` and `save.py`.

## Limitations

- The dataset is synthesised, and its authors warn against using it in production systems.
- Features and settings were adjusted after seeing cross-validation results, so those scores may be optimistic.
- The demo database is very small, so ML scores in the app are not reliable probabilities. The impossible travel rule is the main alert.
- VPNs and proxies can cause false alerts.
- There is no user authentication, so use demo data only.
- On the hosted demo, added logins are temporary.

## Dataset credit

Wiefling, S., Jørgensen, P. R., Thunem, S., and Lo Iacono, L. "Pump Up Password Security! Evaluating and Enhancing Risk-Based Authentication on a Real-World Large-Scale Online Service." ACM Transactions on Privacy and Security (2022). https://doi.org/10.1145/3546069

Data: https://doi.org/10.5281/zenodo.6782156 (CC BY 4.0)
