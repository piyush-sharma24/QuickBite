from app.database.database import db

user_collection = db["users"]

def init_user_indexes():
    """
    Creates a unique index on the email field to prevent duplicate registration 
    race conditions at the database level.
    """
    user_collection.create_index("email", unique=True)


try:
    init_user_indexes()
except Exception:
    pass