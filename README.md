# Retail Basket Value Prediction System

Estimate retail basket values from transaction CSVs with an XGBoost model. The React dashboard lets users upload data, inspect predictions, compare estimates with observed invoice totals, and review model metrics.

[Live app](https://retail-basket-value-prediction-syst.vercel.app) · [API health](https://retail-basket-api.onrender.com/api/health/)

![Sign-in page of the Retail Basket Value Prediction System](assets/login-preview.jpg)

## What it does

- Validates CSV uploads and stores them privately in Supabase Storage.
- Generates a basket estimate, confidence indicator, and feature insights.
- Shows prediction history, visualizations, and performance metrics in a responsive dashboard.
- Uses Django token authentication with user-scoped data.

The model's held-out training split achieved **R² 0.9102**. This offline result does not guarantee accuracy for new stores or future transactions. Observed values come from the latest invoice in the uploaded CSV; the estimate can differ.

## Stack

React · Vite · Tailwind CSS · Django REST Framework · XGBoost · PostgreSQL · Supabase Storage

## Run locally

Use Python 3.11, Node.js, and PostgreSQL or local SQLite. Copy `backend/.env.example` to `backend/.env` and set a unique `SECRET_KEY`.

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

In another terminal, from the repository root:

```bash
npm ci
npm run dev
```

Open `http://localhost:3000`. Vite proxies `/api` to the local Django server. The trained model artifacts are included. To retrain, run `python backend/ml/train_model.py` from the repository root; the training CSV is in `Data/`.

CSV uploads must be at most **50 MB** and include `InvoiceNo`, `Quantity`, `UnitPrice`, and `InvoiceDate`. `CustomerID` is optional.

## Deployment

The frontend runs on Vercel and Django runs on Render. Set `VITE_API_URL=https://retail-basket-api.onrender.com` in Vercel Production and redeploy after changing it. On Render, use `backend` as the root directory, Python `3.11.11`, and `/api/health/` as the health check path.

```text
Build: pip install -r requirements.txt && python manage.py collectstatic --noinput
Start: python manage.py migrate && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT
```

Render needs `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS`, `DATABASE_URL` (Supabase session pooler URI with SSL), `DB_SCHEMA=retail`, `SUPABASE_URL`, `SUPABASE_STORAGE_SERVICE_KEY`, and `SUPABASE_STORAGE_BUCKET=retail-datasets`. Set `FRONTEND_URL`, `CORS_ALLOWED_ORIGINS`, and `CSRF_TRUSTED_ORIGINS` to the Vercel HTTPS origin. Keep database and Storage credentials on the server only. Password reset email additionally needs `BREVO_EMAIL` and `BREVO_API_KEY`.

Render Free sleeps after inactivity, so the first request can be slow. For consistently responsive production use, choose an always-on backend plan.

## Checks

```bash
cd backend && python manage.py test api.tests
npm run build
```

[Supabase schema SQL](backend/sql/) · [Backend configuration example](backend/.env.example) · [License](LICENSE)
