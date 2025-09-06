from typing import List, Dict
from ..llm import creative_llm, SYSTEM_MESSAGE
from ..config import get_settings
from langchain.schema import HumanMessage, AIMessage
import logging

logger = logging.getLogger(__name__)
_settings = get_settings()

def create_conversation_summary(messages: List[Dict]) -> str:
    """
    Create a summary for conversation metadata
    """
    if len(messages) < 5:
        return "New conversation"
    context_messages = messages[:3] + messages[-2:]
    return summarize_messages(context_messages)
