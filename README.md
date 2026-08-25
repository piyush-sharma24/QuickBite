# QuickBite — Food Delivery Platform

A full-stack food delivery platform with 4 dedicated management panels (Customer Web App, Restaurant Owner Portal, Executive Admin Command Center, and Delivery Partner Portal).

---

## Architecture Overview

```
Project Root /
├── backend/                     # FastAPI REST API Service (Port 8000)
│   ├── app/
│   │   ├── main.py              # Application entrypoint & routes
│   │   ├── models/              # MongoDB collections & helpers
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── routers/             # API Router endpoints
│   │   ├── utils/               # JWT authentication handlers
│   │   └── database/            # MongoDB connection
│   └── requirements.txt
│
├── frontend/                    # Django Web Application (Port 8001)
│   ├── manage.py
│   ├── config/                  # Django project settings & URLs
│   ├── home/                    # Customer Web App
│   ├── restaurantpanel/         # Restaurant Owner Panel
│   ├── adminpanel/              # Executive Admin Command Center
│   ├── deliverypanel/           # Delivery Partner Panel
│   └── static/                  # Shared brand design system CSS & JS
│
└── docker-compose.yml           # Unified Docker orchestration
```

---

## Local Development Setup

### 1. Backend Service (FastAPI)
```bash
cd backend
python -m venv venv
venv\Scripts\activate          # On Windows
pip install -r requirements.txt
uvicorn app.main:app --port 8000 --reload
```

### 2. Frontend Web Application (Django)
```bash
cd frontend
python -m venv venv
venv\Scripts\activate          # On Windows
pip install -r requirements.txt
python manage.py runserver 8001
```

---

## Portal Port Access

- **Customer App**: `http://127.0.0.1:8001/`
- **Restaurant Panel**: `http://127.0.0.1:8001/restaurant/`
- **Admin Command Center**: `http://127.0.0.1:8001/adminpanel/`
- **Delivery Partner Panel**: `http://127.0.0.1:8001/delivery/`
- **FastAPI API Docs**: `http://127.0.0.1:8000/docs`
