from pydantic import BaseModel
from typing import Optional, List

class Reference(BaseModel):
    title: str
    url: str
    
class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None
    user_name: Optional[str] = "User"

class ChatResponse(BaseModel):
    response_text: str
    references: Optional[List[Reference]] = None
    conversation_id: str
    