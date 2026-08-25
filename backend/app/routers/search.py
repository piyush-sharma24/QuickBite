from fastapi import APIRouter
from bson import ObjectId


from app.models.restaurant_model import restaurant_collection
from app.models.menu_model import menu_collection

router = APIRouter(tags=["Search"])


@router.get("/search")
def search(q: str = ""):

    q = q.strip().lower()

    if not q:
        return {
            "restaurants": [],
            "menu_items": []
        }

    restaurants = []

    for restaurant in restaurant_collection.find():

        if (
            q in restaurant.get("name", "").lower()
            or q in restaurant.get("cuisine", "").lower()
            or q in restaurant.get("address", "").lower()
        ):

            restaurant["_id"] = str(restaurant["_id"])

            restaurants.append(restaurant)

    menu_items = []

    for item in menu_collection.find():

        food = item.get("food_name", "").lower()
        category = item.get("category", "").lower()
        description = item.get("description", "").lower()

        if (
            q in food
            or q in category
            or q in description
        ):

            item["_id"] = str(item["_id"])

            menu_items.append(item)

    return {
        "restaurants": restaurants,
        "menu_items": menu_items
    }