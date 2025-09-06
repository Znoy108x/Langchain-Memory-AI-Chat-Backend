from fastapi import APIRouter, Query, HTTPException, status
from ..database import messages_collection
from typing import Optional
from ..config import  get_settings
from ..services.redis_service import redis_service
import json
from bson import ObjectId
from ..models import MessageOut, MessageCreate
from ..utils import data_with_created_at,get_message_cache_key 

router = APIRouter(prefix="/messages", tags=["messages"])

_settings = get_settings()

@router.get("/{conversation_id}", status_code=status.HTTP_200_OK)
def get_all_conversation_messages(conversation_id: str, user_id: str, limit: int = Query(_settings.LATEST_MESSAGE_SIZE, gt=1, lt=100), before_id: Optional[str] = None):
    try:
        cache_key = get_message_cache_key(conversation_id)
        if not before_id:
            cached_messages = redis_service.get(cache_key)
            if cached_messages:
                return json.loads(cached_messages)
        query = {
            "conversation_id": conversation_id,
            "user_id": user_id,  
        }
        if before_id:
            try:
                query["_id"] = {"$lt": ObjectId(before_id)}
            except Exception as e:
                raise HTTPException(status_code=404, detail="Invalid Cursor " + str(e))
        # Limit messages from Oldest -> Latest which are less than before_id
        conversation_messages = list(messages_collection.find(query).sort("id", -1).limit(limit))
        conversation_messages.reverse()
        next_before_cursor = str(conversation_messages[0]["_id"]) if len(conversation_messages) == limit else None
        if not before_id:
            redis_service.set(cache_key, json.dumps(conversation_messages), ex=20)
        return {"messages" : [MessageOut(**message) for message in conversation_messages], "next_before_cursor" : next_before_cursor}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/{conversation_id}", status_code=status.HTTP_201_CREATED)
def add_new_message(payload : MessageCreate):
    message_data = data_with_created_at(payload.model_dump())
    db_response = messages_collection.insert_one(message_data)
    if not db_response.inserted_id:
        raise HTTPException(status_code=500, detail="Something went wrong while inserting message")
    cache_key = get_message_cache_key(payload.conversation_id)
    redis_service.delete(cache_key)
    return MessageOut(**message_data)