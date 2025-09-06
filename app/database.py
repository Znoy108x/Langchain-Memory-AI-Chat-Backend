from pymongo import MongoClient, ASCENDING, DESCENDING
from app.config import get_settings
from pymongo.collection import Collection
import logging

logger = logging.getLogger(__name__)

_settings = get_settings()

try:
    client = MongoClient(_settings.MONGO_URI, serverSelectionTimeoutMS=5000)
    client.admin.command('ping')
    logger.info("Successfully connected to MongoDB")
except Exception as e:
    logger.error(f"Failed to connect to MongoDB: {e}")
    raise

db = client[_settings.MONGO_DB]

users_collection: Collection = db["users"]
conversations_collection: Collection = db["conversations"]
messages_collection: Collection = db["messages"]

try:
    # User indexes
    users_collection.create_index("email", unique=True, sparse=True)
    # Conversation indexes
    conversations_collection.create_index([("user_id", ASCENDING), ("updated_at", DESCENDING)])
    conversations_collection.create_index("title")
    # Message indexes
    messages_collection.create_index([("conversation_id", ASCENDING), ("created_at", ASCENDING)])
    messages_collection.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    # Message indexes
    messages_collection.create_index([("conversation_id", ASCENDING), ("_id", DESCENDING)])
    logger.info("Database indexes created successfully")
except Exception as e:
    logger.error(f"Failed to create indexes: {e}")
    raise