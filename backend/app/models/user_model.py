from app.database.database import db

user_collection = db["users"]


def init_user_indexes():
    user_collection.create_index("email", unique=True)


try:
    init_user_indexes()
except Exception:
    pass