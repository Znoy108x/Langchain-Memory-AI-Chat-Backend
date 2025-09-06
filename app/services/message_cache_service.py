from ..config import get_settings
from ..database import messages_collection
from ..utils import get_message_cache_key, data_with_created_at, validate_object_id
from .redis_service import redis_service
import json
import logging
from fastapi import HTTPException

logger = logging.getLogger(__name__)
_settings = get_settings()

CACHE_TTL = 300

def get_recent_messages(conversation_id: str):
    """Get recent messages with Redis caching"""
    if not redis_service.is_connected:
        return _get_messages_from_db(conversation_id)
    try:
        key = get_message_cache_key(conversation_id)
        cached = redis_service.get(key)
        if cached:
            try:
                return json.loads(cached)
            except Exception as e:
                logger.error(f"Error deserializing cached messages: {e}")
                redis_service.delete(key)
        messages = _get_messages_from_db(conversation_id)
        if messages:
            redis_service.set(key, json.dumps(messages), ex=CACHE_TTL)
        return messages
    except Exception as e:
        logger.error(f"Error getting recent messages: {e}")
        return _get_messages_from_db(conversation_id)

def _get_messages_from_db(conversation_id: str):
    """Get messages directly from database"""
    try:
        query = {"conversation_id": conversation_id}
        messages = list(messages_collection.find(query).sort("created_at", -1).limit(_settings.LATEST_MESSAGE_SIZE))
        messages.reverse()
        return [{"role": msg["role"], "content": msg["content"], "created_at": msg["created_at"].isoformat()} for msg in messages]
    except Exception as e:
        logger.error(f"Error getting messages from DB: {e}")
        return []

def append_message_to_db(conversation_id: str, role: str, content: str, user_id: str):
    """Add a new message to the conversation"""
    try:
        message_data = data_with_created_at({
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "user_id": user_id
        })
        db_response = messages_collection.insert_one(message_data)
        if not db_response.inserted_id:
            raise HTTPException(status_code=500, detail="Something went wrong while inserting message")
        append_message_to_cache(conversation_id, role, content, message_data["created_at"])
        return str(db_response.inserted_id)
        
    except Exception as e:
        logger.error(f"Error appending message: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to save message: {str(e)}")

def append_message_to_cache(conversation_id: str, role: str, content: str, created_at):
    """Add a new message to the existing cache"""
    if not redis_service.is_connected:
        logger.warning("Redis is not connected, cannot append message to cache")
        return
    try:
        cache_key = get_message_cache_key(conversation_id)
        cached = redis_service.get(cache_key)
        messages = []
        if cached:
            try:
                messages = json.loads(cached)
            except Exception as e:
                logger.error(f"Error deserializing cached messages: {e}")
                messages = []
        new_message = {
            "role": role,
            "content": content,
            "created_at": created_at.isoformat()
        }
        messages.append(new_message)
        if len(messages) > _settings.LATEST_MESSAGE_SIZE:
            messages = messages[-_settings.LATEST_MESSAGE_SIZE:]
        redis_service.set(cache_key, json.dumps(messages), ex=CACHE_TTL)
        logger.info(f"Added new message to cache for conversation {conversation_id}")
    except Exception as e:
        logger.error(f"Error appending message to cache: {e}")
        invalidate_window_cache(conversation_id)

def invalidate_window_cache(conversation_id: str):
    """Clear Redis cache for a conversation"""
    if redis_service.is_connected:
        try:
            cache_key = get_message_cache_key(conversation_id)
            redis_service.delete(cache_key)
        except Exception as e:
            logger.error(f"Error invalidating cache: {e}")