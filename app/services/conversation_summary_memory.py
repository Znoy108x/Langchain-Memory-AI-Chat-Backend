from typing import Dict, List, Optional
from langchain.memory import ConversationSummaryBufferMemory
from langchain.schema import HumanMessage, AIMessage, SystemMessage
from ..config import get_settings
from ..llm import creative_llm
from .redis_service import redis_service
import json
import logging
from datetime import datetime

logger = logging.getLogger(__name__)
_settings = get_settings()

_local_cache: Dict[str, ConversationSummaryBufferMemory] = {}
_ttl_seconds = 3600
_max_token_limit = _settings.MAX_TOKEN_LIMIT

def get_or_create_memory(conversation_id: str, initial_messages: List[Dict] = None) -> ConversationSummaryBufferMemory:
    """
    Get existing memory or create new ConversationSummaryBufferMemory
    """
    if conversation_id in _local_cache:
        logger.info(f"Using local cached summary memory for {conversation_id}")
        return _local_cache[conversation_id]
    
    if redis_service.is_connected:
        memory = _restore_memory_from_redis(conversation_id)
        if memory:
            _local_cache[conversation_id] = memory
            logger.info(f"Restored summary memory from Redis for {conversation_id}")
            return memory
    
    logger.info(f"Creating new ConversationSummaryBufferMemory for {conversation_id}")
    memory = ConversationSummaryBufferMemory(
        llm=creative_llm,
        max_token_limit=_max_token_limit,
        return_messages=True
    )
    if initial_messages:
        _add_messages_to_memory(memory, initial_messages)
    _local_cache[conversation_id] = memory
    if redis_service.is_connected:
        _persist_memory_to_redis(conversation_id, memory)
    
    return memory

def add_message_to_memory(conversation_id: str, role: str, content: str):
    """
    Add a new message to the conversation memory
    """
    if conversation_id in _local_cache:
        memory = _local_cache[conversation_id]
        _add_single_message_to_memory(memory, role, content)
        if redis_service.is_connected:
            _persist_memory_to_redis(conversation_id, memory)
        logger.info(f"Added message to summary memory for {conversation_id}")
    else:
        memory = get_or_create_memory(conversation_id)
        _add_single_message_to_memory(memory, role, content)

def get_memory_messages(conversation_id: str) -> List[Dict]:
    """
    Get all messages from memory (including summary if present)
    """
    if conversation_id in _local_cache:
        memory = _local_cache[conversation_id]
        messages = []
        
        has_summary = hasattr(memory, 'moving_summary_buffer') and memory.moving_summary_buffer
        if has_summary:
            messages.append({
                "role": "system",
                "content": f"Conversation summary: {memory.moving_summary_buffer}"
            })
        
        for msg in memory.chat_memory.messages:
            if isinstance(msg, HumanMessage):
                role = "human"
            elif isinstance(msg, AIMessage):
                role = "ai"
            else:
                role = "system"
            
            messages.append({
                "role": role,
                "content": msg.content
            })
        
        return messages
    else:
        return []

def _add_messages_to_memory(memory: ConversationSummaryBufferMemory, messages: List[Dict]):
    """Add multiple messages to memory"""
    try:
        for message in messages:
            role = message.get("role")
            content = message.get("content", "")
            _add_single_message_to_memory(memory, role, content)
    except Exception as e:
        logger.error(f"Error adding messages to memory: {e}")

def _add_single_message_to_memory(memory: ConversationSummaryBufferMemory, role: str, content: str):
    """Add a single message to memory"""
    try:
        ROLE_TO_CLASS = {
            "human": HumanMessage,
            "ai": AIMessage,
            "system": SystemMessage
        }
        if role in ROLE_TO_CLASS:
            msg_class = ROLE_TO_CLASS[role]
            memory.chat_memory.add_message(msg_class(content=content))
        else:
            logger.warning(f"Unknown message role: {role}")
    except Exception as e:
        logger.error(f"Error adding message to memory: {e}")

def _persist_memory_to_redis(conversation_id: str, memory: ConversationSummaryBufferMemory):
    """Persist memory to Redis"""
    if not redis_service.is_connected:
        return
    
    try:
        memory_data = {
            "messages": [
                {
                    "type": type(msg).__name__,
                    "content": msg.content
                }
                for msg in memory.chat_memory.messages
            ],
            "summary": memory.moving_summary_buffer if hasattr(memory, 'moving_summary_buffer') else "",
            "max_token_limit": _max_token_limit,
            "created_at": datetime.now().isoformat()
        }
        
        redis_service.set(
            f"summary_memory:{conversation_id}",
            json.dumps(memory_data),
            ex=_ttl_seconds
        )
        
    except Exception as e:
        logger.error(f"Error persisting memory to Redis: {e}")

def _restore_memory_from_redis(conversation_id: str) -> Optional[ConversationSummaryBufferMemory]:
    """Restore memory from Redis"""
    if not redis_service.is_connected:
        return None
    
    try:
        memory_data = redis_service.get(f"summary_memory:{conversation_id}")
        if not memory_data:
            return None
        
        memory_json = json.loads(memory_data)
        
        memory = ConversationSummaryBufferMemory(
            llm=creative_llm,
            max_token_limit=memory_json.get("max_token_limit", _max_token_limit),
            return_messages=True
        )
        
        ROLE_TO_CLASS = {
            "HumanMessage": HumanMessage,
            "AIMessage": AIMessage,
            "SystemMessage": SystemMessage
        }
        
        for msg_data in memory_json.get("messages", []):
            msg_type = msg_data.get("type")
            content = msg_data.get("content", "")
            
            if msg_type in ROLE_TO_CLASS:
                msg_class = ROLE_TO_CLASS[msg_type]
                memory.chat_memory.add_message(msg_class(content=content))
        
        summary = memory_json.get("summary", "")
        if summary and hasattr(memory, 'moving_summary_buffer'):
            memory.moving_summary_buffer = summary
        
        return memory
        
    except Exception as e:
        logger.error(f"Error restoring memory from Redis: {e}")
        return None

def get_stats() -> Dict:
    """Get memory manager statistics"""
    stats = {
        "local_cache_size": len(_local_cache),
        "redis_available": redis_service.is_connected,
        "ttl_seconds": _ttl_seconds,
        "max_token_limit": _max_token_limit,
        "conversation_ids": list(_local_cache.keys())
    }
    
    if redis_service.is_connected:
        try:
            info = redis_service.client.info('memory')
            stats["redis_memory_usage"] = info.get('used_memory_human', 'Unknown')
        except Exception as e:
            logger.error(f"Error getting Redis stats: {e}")
    
    return stats
