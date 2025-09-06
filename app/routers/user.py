from bson import ObjectId
from fastapi import APIRouter,status, HTTPException
from ..database import users_collection
from ..models import UserCreate, UserOut
from pymongo.errors import  DuplicateKeyError
from ..utils import data_with_created_at

router = APIRouter(prefix="/users", tags=["users"])

@router.post("/", status_code=status.HTTP_201_CREATED)
def create_user(user : UserCreate):
    try:
        is_user_present = users_collection.find_one({"email": user.email})
        if is_user_present:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User already exists",
            )
        user_data = data_with_created_at(user.model_dump())
        db_result = users_collection.insert_one(user_data)
        if not db_result.inserted_id:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create user",
            )
        return {"id": str(db_result.inserted_id)}

    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User already exists",
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Something went wrong from server side => {}".format(e),
        )

@router.get("/all", status_code=status.HTTP_200_OK)
def get_all_users():
    try:
        db_response = users_collection.find()
        return [UserOut(**user) for user in list(db_response)]
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Something went wrong from server side => {}".format(e),
        )

@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(id:str):
    try:
        query_params = {"_id" : ObjectId(id)}
        is_user_present = users_collection.find_one(query_params)
        if not is_user_present:
            raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User doesn't exist",
           )
        db_result = users_collection.delete_one(query_params)
        if db_result.deleted_count == 0:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete user",
            )
        users_collection.delete_one(query_params)
        return None
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Something went wrong from server side => {}".format(e),
        )