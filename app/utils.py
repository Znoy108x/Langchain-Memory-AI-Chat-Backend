from datetime import datetime, timezone
from bson import ObjectId
from .config import get_settings
import logging

logger = logging.getLogger(__name__)
_settings = get_settings()

def now_utc():
    """Get the current UTC time"""
    return datetime.now(timezone.utc)

def data_with_created_at(doc):
    """Add created_at and updated_at to the document"""
    if not doc:
        return {}
    d = dict(doc)
    d["created_at"] = now_utc()
    d["updated_at"] = now_utc()
    return d

def get_message_cache_key(conversation_id: str) -> str:
    """Get the cache key for the latest messages"""
    return f"conversation:{conversation_id}:latest:{_settings.LATEST_MESSAGE_SIZE}"

def validate_object_id(id_str: str) -> ObjectId:
    """Validate and convert string to ObjectId"""
    try:
        return ObjectId(id_str)
    except Exception:
        raise ValueError(f"Invalid ObjectId: {id_str}")