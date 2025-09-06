from fastapi import APIRouter, HTTPException, status
from ..models import ChatRequest, ChatResponse
from ..database import conversations_collection, messages_collection
from ..services.message_cache_service import get_recent_messages, append_message_to_db
from ..services.conversation_summary_memory import get_or_create_memory, add_message_to_memory, get_stats
from ..services.summarizer import create_conversation_summary
from ..services.conversation_activity_service import update_conversation_activity
from ..llm import creative_llm
from ..utils import now_utc, validate_object_id
from langchain.chains import ConversationChain
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/", response_model=ChatResponse, status_code=status.HTTP_200_OK)
async def chat(request: ChatRequest):
    """
    Main chat endpoint that handles user messages and returns AI responses
    """
    try:
        user_id = request.user_id
        conversation_id = request.conversation_id
        user_message = request.message
        
        if not conversation_id:
            conversation_data = {
                "user_id": user_id,
                "title": "New Conversation",
                "created_at": now_utc(),
                "updated_at": now_utc()
            }
            
            db_response = conversations_collection.insert_one(conversation_data)
            conversation_id = str(db_response.inserted_id)
            logger.info(f"Created new conversation: {conversation_id}")
        try:
            conv_obj_id = validate_object_id(conversation_id)
            conversation = conversations_collection.find_one({
                "_id": conv_obj_id,
                "user_id": user_id
            })
            
            if not conversation:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Conversation not found or access denied"
                )
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid conversation ID format"
            )
        
        recent_messages = get_recent_messages(conversation_id)
        memory = get_or_create_memory(conversation_id, recent_messages)
        
        try:
            conversation_chain = ConversationChain(
                llm=creative_llm,
                memory=memory,
                verbose=False
            )
            ai_response = conversation_chain.predict(input=user_message)
        except Exception as e:
            logger.error(f"LLM error: {e}")
            ai_response = "I apologize, but I'm experiencing some technical difficulties. Please try again."
        
        append_message_to_db(
            conversation_id=conversation_id,
            role="human",
            content=user_message,
            user_id=user_id
        )
        add_message_to_memory(conversation_id, "human", user_message)
        ai_msg_id = append_message_to_db(
            conversation_id=conversation_id,
            role="ai",
            content=ai_response,
            user_id=user_id
        )
        add_message_to_memory(conversation_id, "ai", ai_response)
        update_conversation_activity(conversation_id)
        if conversation.get("title") == "New Conversation":
            title = create_conversation_summary([
                {"role": "human", "content": user_message},
                {"role": "ai", "content": ai_response}
            ])
            conversations_collection.update_one(
                {"_id": conv_obj_id},
                {"$set": {"title": title}}
            )
        
        logger.info(f"Chat completed for conversation {conversation_id}")
        
        return ChatResponse(
            conversation_id=conversation_id,
            response=ai_response,
            message_id=ai_msg_id
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in chat endpoint: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )

@router.get("/{conversation_id}/history")
async def get_chat_history(conversation_id: str, user_id: str, limit: int = 50):
    """
    Get chat history for a conversation
    """
    try:
        conv_obj_id = validate_object_id(conversation_id)
        conversation = conversations_collection.find_one({
            "_id": conv_obj_id,
            "user_id": user_id
        })
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied"
            )
        
        messages = list(messages_collection.find({
            "conversation_id": conversation_id,
            "user_id": user_id
        }).sort("created_at", 1).limit(limit))
        
        return {
            "conversation_id": conversation_id,
            "messages": [
                {
                    "id": str(msg["_id"]),
                    "role": msg["role"],
                    "content": msg["content"],
                    "created_at": msg["created_at"].isoformat()
                }
                for msg in messages
            ]
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chat history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve chat history"
        )

@router.get("/cache/stats")
async def get_cache_stats():
    """
    Get conversation summary memory statistics for monitoring
    """
    try:
        stats = get_stats()
        return {
            "memory_stats": stats,
            "message": "Memory statistics retrieved successfully"
        }
    except Exception as e:
        logger.error(f"Error getting memory stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve memory statistics"
        )