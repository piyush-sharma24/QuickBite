from fastapi import APIRouter, HTTPException, status
from bson import ObjectId
from bson.errors import InvalidId

from app.models.address_model import address_collection
from app.schemas.address_schema import AddressCreate, AddressUpdate

router = APIRouter(tags=["Addresses"])


@router.post("/addresses")
def create_address(address: AddressCreate):
    """
    Creates a new delivery address for a user.
    If it's the user's first address or marked default, ensures it's set as default.
    """
    try:
        address_data = address.model_dump()
    except AttributeError:
        address_data = address.dict()

    user_id = address_data.get("user_id")
    existing_count = address_collection.count_documents({"user_id": user_id})

    if existing_count == 0 or address_data.get("is_default"):
        address_data["is_default"] = True
        address_collection.update_many(
            {"user_id": user_id},
            {"$set": {"is_default": False}}
        )
    else:
        address_data["is_default"] = address_data.get("is_default", False)

    result = address_collection.insert_one(address_data)

    return {
        "success": True,
        "message": "Address added successfully",
        "address_id": str(result.inserted_id)
    }


@router.get("/addresses/{user_id}")
def get_addresses(user_id: str):
    """
    Retrieves all saved delivery addresses for a specific user.
    """
    addresses = []
    for address in address_collection.find({"user_id": user_id}):
        address["_id"] = str(address["_id"])
        addresses.append(address)

    return addresses


@router.put("/addresses/{address_id}")
def update_address(address_id: str, address: AddressUpdate):
    """
    Updates an existing delivery address.
    """
    try:
        obj_id = ObjectId(address_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid address ID format."
        )

    try:
        update_data = address.model_dump(exclude_none=True)
    except AttributeError:
        update_data = address.dict(exclude_none=True)

    existing = address_collection.find_one({"_id": obj_id})
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found"
        )

    if update_data.get("is_default"):
        address_collection.update_many(
            {"user_id": existing["user_id"]},
            {"$set": {"is_default": False}}
        )

    result = address_collection.update_one(
        {"_id": obj_id},
        {"$set": update_data}
    )

    if result.matched_count == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found"
        )

    return {
        "success": True,
        "message": "Address updated successfully"
    }


@router.delete("/addresses/{address_id}")
def delete_address(address_id: str):
    """
    Deletes a delivery address.
    """
    try:
        obj_id = ObjectId(address_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid address ID format."
        )

    address = address_collection.find_one({"_id": obj_id})
    if not address:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found"
        )

    was_default = address.get("is_default", False)
    user_id = address.get("user_id")

    address_collection.delete_one({"_id": obj_id})

    if was_default:
        next_address = address_collection.find_one({"user_id": user_id})
        if next_address:
            address_collection.update_one(
                {"_id": next_address["_id"]},
                {"$set": {"is_default": True}}
            )

    return {
        "success": True,
        "message": "Address deleted successfully"
    }


@router.put("/addresses/default/{address_id}")
def make_default(address_id: str):
    """
    Sets a specific address as the default for the user.
    """
    try:
        obj_id = ObjectId(address_id)
    except InvalidId:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid address ID format."
        )

    address = address_collection.find_one({"_id": obj_id})

    if not address:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Address not found"
        )

    address_collection.update_many(
        {"user_id": address["user_id"]},
        {"$set": {"is_default": False}}
    )

    address_collection.update_one(
        {"_id": obj_id},
        {"$set": {"is_default": True}}
    )

    return {
        "success": True,
        "message": "Default address updated"
    }