from fastapi import APIRouter, status, HTTPException
from ..models import ConversationCreate, ConversationOut
from ..database import conversations_collection
from ..utils import  data_with_created_at

router = APIRouter(prefix="/conversation", tags=["conversation"])

@router.post("/{user_id}", status_code=status.HTTP_201_CREATED)
def create_conversation(payload : ConversationCreate):
    try:
        conversation_data = data_with_created_at(payload.model_dump())
        db_response = conversations_collection.insert_one(conversation_data)
        if not db_response.inserted_id:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Could not create conversation"
            )
        return {"id": str(db_response.inserted_id)}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Something went wrong from server side => {}".format(e),
        )

@router.get("/{user_id}")
def list_conversations(user_id: str):
    cur = conversations_collection.find({"user_id": user_id}).sort("updated_at", -1)
    return [ConversationOut(**c) for c in cur]