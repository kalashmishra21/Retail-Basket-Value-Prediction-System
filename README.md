# 🛒 Retail Basket Value Prediction System

A machine learning web application that predicts retail basket values using **XGBoost**. Built with React, Django REST Framework, and PostgreSQL.

**Live app:** https://retail-basket-value-prediction-syst.vercel.app

**API health:** https://retail-basket-api.onrender.com/api/health/

![Retail Basket Predictor sign-in page](assets/login-preview.jpg)

The frontend runs on Vercel, the Django API on Render, and private dataset storage and PostgreSQL on Supabase. Sign up, upload a CSV, then review the model estimate alongside the observed value of the latest invoice. The estimate is not guaranteed to match that observed value.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-4.2-green.svg)](https://www.djangoproject.com/)
[![React](https://img.shields.io/badge/React-18.2-61DAFB.svg)](https://reactjs.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791.svg)](https://www.postgresql.org/)

---

## 🎯 Overview

**RBVPS** helps retail businesses estimate retail basket values from transaction data. The current model's held-out training split has R² 0.9102; this offline result is not a guarantee of performance on new stores or future data.

### Key Capabilities
- Real-time basket value predictions with confidence scores
- Recorded, normalized input profiles for review
- Performance metrics tracking (RMSE, MAE, R²)
- Interactive data visualization
- Historical prediction management

---

## ✨ Features

### 🤖 Machine Learning
- **XGBoost Regressor**; latest held-out training split R²: 0.9102
- Model confidence heuristic and input outlier detection
- Per-prediction input profile inspection

### 📊 Analytics Dashboard
- Real-time RMSE, MAE, R² metrics
- 7-day trend visualization
- Scatter plots and error distribution
- Category-wise performance analysis

### 🔐 Security
- Token-based authentication
- Password reset via email
- Secure session management
- User data isolation

### 📁 Data Management
- CSV file upload with validation
- Paginated prediction history
- Individual record download
- Bulk operations support

### 🎨 User Interface
- Dark/Light mode
- Responsive design
- Real-time updates
- Clean, modern UI

---

## 🛠️ Tech Stack

**Frontend:** React 18, Vite, Tailwind CSS, Axios  
**Backend:** Django 4.2, Django REST Framework, PostgreSQL  
**ML:** XGBoost, NumPy, Pandas, Scikit-learn  
**DevOps:** Docker, Docker Compose, Nginx, Gunicorn

---

## 📂 Project Structure

```
├── backend/                 # Django REST API
│   ├── api/                # Models, views, serializers
│   ├── ml/                 # ML models and training
│   └── config/             # Django settings
├── src/                    # React frontend
│   ├── pages/              # Page components
│   ├── components/         # Reusable components
│   └── services/           # API client
├── Data/                   # Training dataset
├── docker-compose.yml      # Docker orchestration
└── README.md              # Documentation
```

---

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- Git

### Installation

```bash
# Clone repository
git clone https://github.com/kalashmishra21/Retail-Basket-Value-Prediction-System.git
cd Retail-Basket-Value-Prediction-System

# Configure environment
cp backend/.env.example backend/.env
cp .env.example .env
# Set a unique SECRET_KEY in backend/.env
# Set POSTGRES_PASSWORD in a root .env file before running docker compose

# Start services
docker compose up -d

# Check status
docker compose ps
```

**Access Application:**
- Frontend: `http://localhost:3001`
- Backend API: `http://localhost:8000`
- Health Check: `http://localhost:8000/api/health/`

### Stop Services
```bash
docker compose down
```

---

## 💻 Local Development

### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
```

### Frontend Setup
```bash
npm ci
npm run dev
```

Open `http://localhost:3000`. Vite forwards `/api` to Django on port 8000. The repository includes the trained model for inference.

### Deploy the frontend on Vercel

The deployed Django origin is `https://retail-basket-api.onrender.com`. Set `VITE_API_URL=https://retail-basket-api.onrender.com` for Vercel Production and redeploy after changing this build-time variable. Do not append `/api`; the frontend adds it. Run migrations before serving requests.

The Render web service uses `backend` as its root directory, `pip install -r requirements.txt && python manage.py collectstatic --noinput` as its build command, and `python manage.py migrate && gunicorn config.wsgi:application --bind 0.0.0.0:$PORT` as its start command. Pin `PYTHON_VERSION=3.11.11` because the locked ML dependencies do not support Render's newer default Python version. Set health check path to `/api/health/`.

Render's Free web services sleep after 15 minutes without inbound traffic. The first request after sleep can take about a minute; a consistently sub-five-second response requires an always-on backend plan. The app no longer adds a database write to every API request or an artificial delay before prediction results.

On the Django host, set a unique `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS=retail-basket-api.onrender.com`, and `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, and `FRONTEND_URL` to `https://retail-basket-value-prediction-syst.vercel.app`. Keep the database and Storage secrets in Render only.

### Supabase PostgreSQL

The new `retail-basket-predictor` project in the `kalashmishra21` organization uses the private `retail` schema. The initial schema and 27 existing Django migration records were applied to the empty project. This app continues to use Django's account and token endpoints.

On the **Django backend host**, copy the session pooler connection string from the Supabase project's **Connect** panel, including its database password. Set `DATABASE_URL` to that URI with `sslmode=require` and set `DB_SCHEMA=retail`. Keep the connection string and `SECRET_KEY` in the backend's private environment. For a backend with IPv6 connectivity, the project's direct PostgreSQL connection is also available. Set `FRONTEND_URL` to the frontend's HTTPS origin for password reset links.

The applied SQL is recorded in [bootstrap_supabase.sql](backend/sql/bootstrap_supabase.sql) and [harden_private_schema.sql](backend/sql/harden_private_schema.sql). Tables have row-level security enabled with no Data API policies. The `anon` and `authenticated` roles cannot use this schema. Run `python manage.py migrate` on the configured Django backend to run post-migration permission setup and to apply future Django migrations. New private tables also need row-level security enabled.

Dataset CSVs use the private `retail-datasets` Storage bucket (50 MB per object). The bucket is provisioned by [retail_dataset_storage.sql](backend/sql/retail_dataset_storage.sql); Django uploads files under a numeric user-id prefix and accesses them with a server-only Supabase key. Set `SUPABASE_URL` and `SUPABASE_STORAGE_SERVICE_KEY` in the Django host environment. Never put the storage key in Vercel/Vite variables. Local development and tests use `MEDIA_ROOT` when those values are blank; production with `DB_SCHEMA=retail` fails fast if durable storage is not configured. Existing local file paths continue to work after deployment while their files remain available on that host.

New predictions compare the model output with the mean of observed invoice totals from the uploaded CSV. Predictions created with earlier versions may have simulated actual values.

Password reset emails require `BREVO_EMAIL`, `BREVO_API_KEY`, and `FRONTEND_URL` on Django. Set `FRONTEND_URL` to the browser-facing frontend origin. Reset links expire after one hour and invalidate existing API tokens when used. Keep Django's `SECRET_KEY` stable across restarts so issued links remain valid until they expire.

### Train ML Model
```bash
cd backend
python ml/train_model.py
```

---

## 📊 Dataset Format

Required CSV columns:

| Column | Type | Description |
|--------|------|-------------|
| InvoiceNo | String | Transaction ID |
| Quantity | Integer | Item quantity |
| UnitPrice | Float | Item price |
| InvoiceDate | DateTime | Transaction timestamp |
| CustomerID | String | Customer identifier |

**Supported formats:** CSV
**Max file size:** 50 MB

---

## 📡 API Endpoints

### Authentication
```http
POST /api/auth/register/
POST /api/auth/login/
POST /api/auth/logout/
POST /api/auth/forgot-password/
POST /api/auth/reset-password/
```

### Predictions
```http
GET    /api/predictions/
POST   /api/predictions/
GET    /api/predictions/{id}/
DELETE /api/predictions/{id}/
GET    /api/predictions/{id}/download/
```

### Metrics
```http
GET /api/metrics/latest/
GET /api/metrics/trends/
GET /api/metrics/summary/
GET /api/metrics/timeseries/
```

### Visualization
```http
GET /api/visualization/summary/
GET /api/visualization/scatter/
GET /api/visualization/error-distribution/
GET /api/visualization/category-analysis/
```

### Explainability
```http
GET /api/explainability/{prediction_id}/
```

---

## 🔄 How It Works

1. **Upload Data** → User uploads CSV file
2. **Validation** → System validates schema and data quality
3. **Feature Engineering** → Extract features from transactions
4. **ML Inference** → XGBoost model predicts basket value
5. **Results** → Display prediction with confidence score
6. **Analytics** → Track performance metrics over time

---

## 🧪 Testing

```bash
# Backend tests
cd backend
python manage.py test

# Frontend tests
npm test
```

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/NewFeature`)
3. Commit changes (`git commit -m 'Add NewFeature'`)
4. Push to branch (`git push origin feature/NewFeature`)
5. Open Pull Request

---

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**Kalash Mishra**  
📧 kalashji21@gmail.com  
🔗 [GitHub](https://github.com/kalashmishra21) | [LinkedIn](https://www.linkedin.com/in/kalashmishra21/)

---

## 🔧 Troubleshooting

**Database Connection Issues:**
- Verify PostgreSQL is running: `docker compose ps`
- Check credentials in `backend/.env`

**CORS Errors:**
- Update `ALLOWED_HOSTS` in backend settings
- For local development, check `/api/health/` on the Vite origin and confirm Django is running on port 8000. For Vercel, check the HTTPS origin in `VITE_API_URL` and redeploy after editing it.

**Email Not Sending:**
- Check `BREVO_API_KEY` in `backend/.env`
- Verify email service configuration

**Docker Build Fails:**
- Clear cache: `docker system prune -a`
- Rebuild: `docker compose build --no-cache`

---

**⭐ Star this repo if you find it helpful!**

© 2024 Retail Basket Value Prediction System
