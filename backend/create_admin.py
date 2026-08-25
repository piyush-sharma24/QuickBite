from app.models.admin_model import admin_collection
from app.utils.security import hash_password

username = "admin"

password = "QuickBite@123"

existing = admin_collection.find_one(
    {"username": username}
)

if existing:
    print("Admin already exists.")
else:

    admin = {

        "username": username,

        "password": hash_password(password),

        "role": "Super Admin"

    }

    admin_collection.insert_one(admin)

    print("Admin Created Successfully")