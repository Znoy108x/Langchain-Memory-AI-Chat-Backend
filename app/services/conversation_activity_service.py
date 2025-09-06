from typing import List, Dict, Optional
from ..config import get_settings
from ..database import conversations_collection
from ..utils import now_utc, validate_object_id
import logging

logger = logging.getLogger(__name__)
_settings = get_settings()

def update_conversation_activity(conversation_id: str):
    """
    Update conversation's last activity timestamp
    """
    try:
        conversations_collection.update_one(
            {"_id": validate_object_id(conversation_id)},
            {"$set": {"updated_at": now_utc()}}
        )
    except Exception as e:
        logger.error(f"Error updating conversation activity: {e}")

