from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .routers import user, message, conversation, chat
from .config import get_settings
from .services.redis_service import redis_service
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

settings = get_settings()

app = FastAPI(
    title="Memory Based Chat Bot",
    description="A production-ready chatbot with conversation memory and summarization",
    version="1.0.0",
    debug=settings.DEBUG
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user.router)
app.include_router(conversation.router)
app.include_router(message.router)
app.include_router(chat.router)

@app.on_event("startup")
async def startup_event():
    """Initialize Redis connection on startup"""
    if redis_service.is_connected:
        logging.info("Redis connection established successfully")
    else:
        logging.warning("Redis connection failed - some features may not work properly")

@app.get("/")
def health_check():
    return {
        "message": "Memory Based Chat Bot is running!",
        "status": "healthy",
        "version": "1.0.0",
        "redis_connected": redis_service.is_connected
    }

@app.get("/health")
def detailed_health_check():
    """Detailed health check including Redis status"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "redis": {
            "connected": redis_service.is_connected,
            "client_available": redis_service.client is not None
        },
        "services": {
            "database": "connected", 
            "redis": "connected" if redis_service.is_connected else "disconnected"
        }
    }