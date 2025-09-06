from .config import get_settings
from langchain_openai import ChatOpenAI
from langchain.schema import SystemMessage
import logging

logger = logging.getLogger(__name__)

settings = get_settings()

try:
    creative_llm = ChatOpenAI(
        model=settings.LLM_MODEL, 
        temperature=settings.LLM_TEMPERATURE, 
        api_key=settings.OPENAI_API_KEY,
    )
    logger.info(f"LLM initialized with model: {settings.LLM_MODEL}")
except Exception as e:
    logger.error(f"Failed to initialize LLM: {e}")
    raise

SYSTEM_MESSAGE = SystemMessage(content=settings.SYSTEM_PROMPT)