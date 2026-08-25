from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.routers import user
from app.routers import restaurant
from app.routers import menu
from app.routers import cart
from app.routers import order
from app.routers import auth
from app.routers import admin
from app.routers import admin_auth
from app.routers.search import router as search_router
from app.routers.address_router import router as address_router
from app.routers.review_router import router as review_router
from app.routers import forgot_password
from app.routers import restaurant_owner_auth
from app.routers import restaurant_dashboard
from app.routers import upload
from app.routers import delivery_partner_auth
from app.routers import delivery_dashboard
from app.routers import admin_delivery_partner
from app.routers import delivery_orders
from app.routers import offer
from app.routers import coupon
from app.routers import checkout

# app/main.py → parent = app/, parent.parent = project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_DIR = PROJECT_ROOT / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

print("Serving static uploads from:", UPLOAD_DIR)

app = FastAPI(
    title="Smart Food Delivery API",
    version="1.0.0",
)

app.include_router(user.router)
app.include_router(restaurant.router)
app.include_router(menu.router)
app.include_router(cart.router)
app.include_router(order.router)
app.include_router(admin.router)
app.include_router(admin_auth.router)
app.include_router(search_router)
app.include_router(address_router)
app.include_router(review_router)
app.include_router(auth.router)
app.include_router(forgot_password.router)
app.include_router(restaurant_owner_auth.router)
app.include_router(restaurant_dashboard.router)
app.include_router(upload.router)
app.include_router(delivery_partner_auth.router)
app.include_router(delivery_dashboard.router)
app.include_router(admin_delivery_partner.router)
app.include_router(delivery_orders.router)
app.include_router(offer.router)
app.include_router(coupon.router)
app.include_router(checkout.router)

# ONLY ONE mount — must be last


app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")