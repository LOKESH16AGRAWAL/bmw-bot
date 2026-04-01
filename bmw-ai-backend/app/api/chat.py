from fastapi import APIRouter, HTTPException
from app.models.chat_models import ChatRequest, ChatResponse
from app.services.agent_service import AgentService

router = APIRouter()
service = AgentService()

@router.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    try:
        response_text, conversation_id, references = service.process_chat(
            request.message,
            request.conversation_id,
            user_name=request.user_name
        )

        return ChatResponse(
            response_text=response_text,
            references=references, 
            conversation_id=conversation_id
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
