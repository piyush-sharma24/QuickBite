from pymongo import MongoClient
from dotenv import load_dotenv
from pathlib import Path
import os


BASE_DIR = Path(__file__).resolve().parents[2]


load_dotenv(BASE_DIR / ".env")

MONGODB_URL = os.getenv("MONGODB_URL")
DATABASE_NAME = os.getenv("DATABASE_NAME")

print("Mongo URL:", MONGODB_URL)
print("Database:", DATABASE_NAME)

client = MongoClient(MONGODB_URL)

db = client[DATABASE_NAME]