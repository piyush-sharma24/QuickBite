# QuickBite — Full-Stack Food Delivery Platform

QuickBite is a full-stack food delivery platform built with **FastAPI, Django, MongoDB, HTML, CSS, and JavaScript**.

The project implements separate interfaces and workflows for **customers, restaurant owners, administrators, and delivery partners**, with a FastAPI backend providing REST APIs and a Django frontend handling the web application.

## Features

### Customer

* User registration and login
* Restaurant discovery and search
* Browse food categories and menus
* Add and manage cart items
* Address management
* Checkout and order placement
* Order history and order details
* Restaurant and food reviews
* Offers and coupon functionality
* Profile management

### Restaurant Owner

* Restaurant owner authentication
* Restaurant dashboard
* Menu management
* Order management
* Restaurant offers
* Reviews
* Restaurant profile and settings

### Admin

* Admin authentication
* Dashboard
* Restaurant management
* User management
* Delivery partner management
* Order monitoring
* Menu/food management
* Coupon management

### Delivery Partner

* Delivery partner authentication
* Available orders
* Active orders
* Order lifecycle management
* Delivery history
* Earnings dashboard
* Profile management

## Architecture

```text
QuickBite/
│
├── backend/
│   ├── app/
│   │   ├── config/
│   │   ├── database/
│   │   ├── models/
│   │   ├── routers/
│   │   ├── schemas/
│   │   ├── services/
│   │   └── utils/
│   ├── create_admin.py
│   ├── Dockerfile
│   └── requirements.txt
│
├── frontend/
│   ├── config/
│   ├── home/
│   ├── restaurantpanel/
│   ├── adminpanel/
│   ├── deliverypanel/
│   ├── manage.py
│   ├── Dockerfile
│   └── requirements.txt
│
├── docker-compose.yml
├── .gitignore
└── README.md
```

## Tech Stack

| Layer            | Technology              |
| ---------------- | ----------------------- |
| Backend API      | FastAPI                 |
| Frontend         | Django                  |
| Database         | MongoDB                 |
| API Validation   | Pydantic                |
| Authentication   | JWT                     |
| Frontend         | HTML, CSS, JavaScript   |
| Containerization | Docker / Docker Compose |
| Version Control  | Git / GitHub            |

## Backend

The backend is built with **FastAPI** and provides REST API endpoints for authentication, users, restaurants, menus, carts, orders, reviews, offers, coupons, delivery partners, and administrative operations.

Backend structure:

```text
backend/app/
├── models/       # Database models
├── schemas/      # Pydantic request/response schemas
├── routers/      # API endpoints
├── utils/        # Authentication and security utilities
├── database/     # Database connection
└── config/       # Application configuration
```

FastAPI API documentation:

```text
http://127.0.0.1:8000/docs
```

## Frontend

The frontend is built with **Django** and contains four major application areas:

```text
frontend/
├── home/              # Customer application
├── restaurantpanel/   # Restaurant owner portal
├── adminpanel/        # Administrative portal
└── deliverypanel/     # Delivery partner portal
```

## Running Locally

### 1. Clone the repository

```bash
git clone https://github.com/piyudabbu123-a11y/QuickBite.git
cd QuickBite
```

### 2. Start the Backend

```bash
cd backend

python -m venv venv
```

Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start FastAPI:

```bash
uvicorn app.main:app --port 8000 --reload
```

Backend API:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 3. Start the Frontend

Open another terminal:

```bash
cd frontend

python -m venv venv
```

Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Run Django:

```bash
python manage.py runserver 8001
```

## Application URLs

| Application      | URL                                 |
| ---------------- | ----------------------------------- |
| Customer         | `http://127.0.0.1:8001/`            |
| Restaurant Panel | `http://127.0.0.1:8001/restaurant/` |
| Admin Panel      | `http://127.0.0.1:8001/adminpanel/` |
| Delivery Panel   | `http://127.0.0.1:8001/delivery/`   |
| FastAPI Docs     | `http://127.0.0.1:8000/docs`        |

## Docker

The project also includes Docker configuration through `docker-compose.yml`.

```bash
docker compose up --build
```

## Project Highlights

* Full-stack application with separate frontend and backend services
* REST API architecture using FastAPI
* Django-based multi-portal frontend
* MongoDB database integration
* JWT-based authentication
* Role-based application workflows
* Restaurant, menu, cart, checkout, and order management
* Admin and delivery partner workflows
* Offers and coupon functionality
* Dockerized project structure

## Future Improvements

* Online payment gateway integration
* Real-time order tracking
* Push notifications
* Production deployment
* Automated testing and CI/CD
* Advanced analytics
* Improved recommendation system

## Author

**Piyush Sharma**

B.Tech Computer Science & Engineering

GitHub:
https://github.com/piyudabbu123-a11y

---

⭐ If you find the project useful, consider starring the repository.
