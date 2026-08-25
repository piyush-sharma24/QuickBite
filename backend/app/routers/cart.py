from fastapi import APIRouter, HTTPException, status

from bson import ObjectId

from app.models.cart_model import cart_collection
from app.models.menu_model import menu_collection
from app.models.restaurant_model import restaurant_collection
from app.schemas.cart_schema import CartItem

router = APIRouter(tags=["Cart"])


@router.get("/cart/item")
def get_cart_item(
    user_id: str,
    menu_id: str
):

    item = cart_collection.find_one(
        {
            "user_id": user_id,
            "menu_id": menu_id
        }
    )

    if not item:

        return {
            "exists": False
        }

    return {

        "exists": True,

        "cart_id": str(item["_id"]),

        "quantity": item["quantity"]

    }


@router.get("/cart/count/{user_id}")
def cart_count(user_id: str):

    count = 0

    for item in cart_collection.find(
        {
            "user_id": user_id
        }
    ):
        count += item["quantity"]

    return {
        "count": count
    }



@router.get("/cart/{user_id}")
def get_cart(user_id: str):

    cart = []

    for item in cart_collection.find(
        {
            "user_id": user_id
        }
    ):

        item["_id"] = str(item["_id"])

        menu = menu_collection.find_one(
            {
                "_id": ObjectId(item["menu_id"])
            }
        )

        if menu:

            item["image"] = menu.get("image")

            item["food_name"] = menu.get("food_name")

            item["price"] = menu.get("price")

        cart.append(item)

    return cart


@router.post("/cart")
def add_to_cart(item: CartItem):

    food = menu_collection.find_one(
        {
            "_id": ObjectId(item.menu_id)
        }
    )

    if not food:
        return {
            "message": "Food Item Not Found"
        }

    if not food.get("available", True):
        raise HTTPException(
            status_code=400,
            detail=f"'{food.get('food_name', 'Item')}' is currently unavailable."
        )

    restaurant = restaurant_collection.find_one(
        {
            "_id": ObjectId(item.restaurant_id)
        }
    )

    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant Not Found")

    if not restaurant.get("is_open", True):
        raise HTTPException(
            status_code=400,
            detail=f"{restaurant.get('restaurant_name', 'Restaurant')} is currently closed and not accepting orders."
        )


    existing_cart_items = list(cart_collection.find({"user_id": item.user_id}))
    if existing_cart_items:
        first_rest_id = existing_cart_items[0].get("restaurant_id", "")
        if first_rest_id and str(first_rest_id) != str(item.restaurant_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Your cart contains items from another restaurant. Replace cart to add items from this restaurant?"
            )



    existing_item = cart_collection.find_one(
        {
            "user_id": item.user_id,
            "menu_id": item.menu_id
        }
    )

    if existing_item:

        new_quantity = existing_item["quantity"] + item.quantity

        new_total = new_quantity * food["price"]

        cart_collection.update_one(
            {
                "_id": existing_item["_id"]
            },
            {
                "$set": {
                    "quantity": new_quantity,
                    "total_price": new_total
                }
            }
        )

        return {
            "message": "Cart Updated Successfully"
        }

    total_price = food["price"] * item.quantity

    cart_data = {

        "user_id": item.user_id,

        "restaurant_id": item.restaurant_id,

        "restaurant_name": restaurant["restaurant_name"],

        "menu_id": item.menu_id,

        "food_name": food["food_name"],

        "description": food["description"],

        "category": food["category"],

        "image": food["image"],

        "price": food["price"],

        "quantity": item.quantity,

        "total_price": total_price

    }

    result = cart_collection.insert_one(cart_data)

    return {
        "success": True,
        "message": "Item Added To Cart",

        "cart_id": str(result.inserted_id)

    }


@router.put("/cart/{cart_id}")
def update_cart(
    cart_id: str,
    quantity: int
):

    cart_item = cart_collection.find_one(
        {
            "_id": ObjectId(cart_id)
        }
    )

    if not cart_item:
        return {
            "message": "Cart Item Not Found"
        }

    total_price = cart_item["price"] * quantity

    cart_collection.update_one(
        {
            "_id": ObjectId(cart_id)
        },
        {
            "$set": {
                "quantity": quantity,
                "total_price": total_price
            }
        }
    )

    return {
        "message": "Cart Updated Successfully"
    }


@router.delete("/cart/{cart_id}")
def delete_cart_item(cart_id: str):

    result = cart_collection.delete_one(
        {
            "_id": ObjectId(cart_id)
        }
    )

    if result.deleted_count == 0:
        return {
            "message": "Cart Item Not Found"
        }

    return {
        "message": "Item Removed From Cart"
    }


@router.delete("/cart/user/{user_id}")
def clear_user_cart(user_id: str):
    result = cart_collection.delete_many({"user_id": user_id})
    return {
        "success": True,
        "message": "Cart Cleared Successfully",
        "deleted_count": result.deleted_count
    }