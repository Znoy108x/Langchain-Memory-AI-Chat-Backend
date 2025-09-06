from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Literal
from datetime import datetime
from bson import ObjectId

Role = Literal["human", "ai", "system"]

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate

    @classmethod
    def validate(cls, v, info):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid ObjectId")
        return ObjectId(v)

    @classmethod
    def __get_pydantic_json_schema__(cls, field_schema):
        field_schema.update(type="string")

class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=4, max_length=20)

class UserOut(BaseModel):
    # Use PyObjectId for the 'id' field
    id: PyObjectId = Field(alias="_id")
    name: str
    email: EmailStr

    # Configure Pydantic to handle custom types and map _id
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

class ConversationCreate(BaseModel):
    user_id: str
    title: Optional[str] = "New Conversation"

class ConversationOut(BaseModel):
    id: PyObjectId = Field(alias="_id")
    user_id: str
    title: str
    created_at: datetime
    updated_at: datetime
    summary: Optional[str] = "No summary available"

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}

class MessageCreate(BaseModel):
    user_id: str
    role: Role
    content: str
    conversation_id: str

class ChatRequest(BaseModel):
    user_id: str
    conversation_id: Optional[str] = None
    message: str

class ChatResponse(BaseModel):
    conversation_id: str
    response: str
    message_id: str

class MessageOut(BaseModel):
    id: PyObjectId = Field(alias="_id")
    user_id: str
    conversation_id: str
    role: Role
    content: str
    created_at: datetime

    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}