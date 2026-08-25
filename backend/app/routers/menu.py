from fastapi import APIRouter
from bson import ObjectId
from app.utils.restaurant_auth import get_current_restaurant
from fastapi import Depends
from app.schemas.menu_schema import MenuItem
from app.models.menu_model import menu_collection

router = APIRouter(tags=["Menu"])


@router.post("/menu")
def add_menu_item(item: MenuItem,  current_owner=Depends(get_current_restaurant) ):


    result = menu_collection.insert_one(item.model_dump())

    return {
        "message": "Food Item Added Successfully",
        "menu_id": str(result.inserted_id)
    }


@router.get("/menu/{restaurant_id}")
def get_menu(restaurant_id: str):

    menu = []

    for item in menu_collection.find({"restaurant_id": restaurant_id}):

        item["_id"] = str(item["_id"])

        menu.append(item)

    return menu




@router.get("/food/{menu_id}")
def get_food(menu_id: str):

    food = menu_collection.find_one(
        {"_id": ObjectId(menu_id)}
    )

    if not food:
        return {
            "message": "Food Item Not Found"
        }

    food["_id"] = str(food["_id"])

    return food









@router.put("/menu/{menu_id}")
def update_menu(menu_id: str, item: MenuItem):

    result = menu_collection.update_one(
        {"_id": ObjectId(menu_id)},
        {"$set": item.model_dump()}
    )

    if result.modified_count == 0:
        return {"message": "No Item Updated"}

    return {"message": "Menu Updated Successfully"}



@router.delete("/menu/{menu_id}")
def delete_menu(menu_id: str):

    result = menu_collection.delete_one(
        {"_id": ObjectId(menu_id)}
    )

    if result.deleted_count == 0:
        return {"message": "Item Not Found"}

    return {"message": "Menu Deleted Successfully"}


@router.get("/all-menu")
def get_all_menu():

    menu_items = list(menu_collection.find())

    for item in menu_items:
        item["_id"] = str(item["_id"])

    return menu_items

@router.get("/restaurant/menu")
def restaurant_menu(current_owner=Depends(get_current_restaurant)):

    restaurant_id = current_owner["restaurant_id"]

    foods = list(
        menu_collection.find(
            {"restaurant_id": restaurant_id}
        )
    )

    for food in foods:
        food["_id"] = str(food["_id"])

    return foods