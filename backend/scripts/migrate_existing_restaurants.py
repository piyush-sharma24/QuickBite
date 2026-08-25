import os
import sys
import re

# Insert parent directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.models.restaurant_model import restaurant_collection
from app.models.restaurant_owner_model import restaurant_owner_collection
from app.utils.security import hash_password

def slugify(text):
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    return re.sub(r'[\s_-]+', '', text)

def run_migration():
    print("=" * 70)
    print(" QUICKBITE RESTAURANT OWNER MIGRATION SCRIPT")
    print("=" * 70)

    restaurants = list(restaurant_collection.find())
    print(f"Found {len(restaurants)} total restaurants in MongoDB.")

    created_count = 0
    skipped_count = 0

    print("\n" + "-" * 75)
    print(f"{'RESTAURANT NAME':<25} | {'OWNER EMAIL':<25} | {'INITIAL PASSWORD':<15}")
    print("-" * 75)

    for rest in restaurants:
        rest_id = str(rest["_id"])
        rest_name = rest.get("restaurant_name") or rest.get("name", "Restaurant")

        # Check if owner already exists
        existing_owner = restaurant_owner_collection.find_one({"restaurant_id": rest_id})
        if existing_owner:
            skipped_count += 1
            print(f"{rest_name:<25} | {existing_owner.get('email', 'N/A'):<25} | [ALREADY EXISTS]")
            continue

        # Generate credentials
        clean_slug = slugify(rest_name) or f"owner_{rest_id[:5]}"
        owner_email = f"{clean_slug}@quickbite.com"
        clean_name = re.sub(r'[^a-zA-Z0-9]', '', rest_name.title())
        temp_password = f"{clean_name}@2026"
        owner_name = f"{rest_name} Owner"
        phone = rest.get("phone") or "9876543210"

        # Check duplicate email
        if restaurant_owner_collection.find_one({"email": owner_email}):
            owner_email = f"{clean_slug}_{rest_id[:4]}@quickbite.com"

        owner_doc = {
            "restaurant_id": rest_id,
            "owner_name": owner_name,
            "email": owner_email,
            "phone": phone,
            "password": hash_password(temp_password),
            "approval_status": "approved",
            "must_change_password": True,
            "created_at": rest.get("created_at") or "2026-07-31T00:00:00Z"
        }

        owner_res = restaurant_owner_collection.insert_one(owner_doc)
        owner_id = str(owner_res.inserted_id)

        # Update restaurant doc
        restaurant_collection.update_one(
            {"_id": rest["_id"]},
            {
                "$set": {
                    "owner_id": owner_id,
                    "owner_email": owner_email,
                    "approval_status": "approved"
                }
            }
        )

        created_count += 1
        print(f"{rest_name:<25} | {owner_email:<25} | {temp_password:<15}")

    print("-" * 75)
    print(f"\nMigration Completed Successfully!")
    print(f"Created Owner Accounts: {created_count}")
    print(f"Skipped Existing Accounts: {skipped_count}")
    print("=" * 70)

if __name__ == "__main__":
    run_migration()
