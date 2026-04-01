import os
import logging
import markdown
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from dotenv import load_dotenv
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

# --------------------------------------------------
# App configuration & Initialization
# --------------------------------------------------
load_dotenv()

agent_name = os.environ.get("AGENT_NAME", "my-agent")
project_endpoint = os.environ.get("PROJECT_ENDPOINT")

app = FastAPI()

# Allow your HTML frontend to talk to this server (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development, allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Azure Clients
# We do this once at startup
# Initialize Azure Clients
try:
    project_client = AIProjectClient(
        endpoint=project_endpoint,
        credential=DefaultAzureCredential()
    )
    # If the project_client doesn't pick up the env var automatically:
    openai_client = project_client.get_openai_client()
    logging.info(f" Azure AI Client Initialized")
except Exception as e:
    logging.info(f"Failed to initialize Azure Client: {e}")


# --------------------------------------------------
# Data Models
# --------------------------------------------------
class ChatRequest(BaseModel):
    # agent_name: Optional[str] = None
    message: str
    conversation_id: Optional[str] = None


class Reference(BaseModel):
    title: str
    url: str

# class ChatResponse(BaseModel):
#     response_text: str
class ChatResponse(BaseModel):
    response_text: str
    conversation_id: str
    references: Optional[List[Reference]] = None

def extract_text_and_references(response):
    assistant_text = ""
    references = []

    for output in response.output:
        if output.type == "message" and output.role == "assistant":
            for content in output.content:
                # Extract main text
                if hasattr(content, "text") and content.text:
                    assistant_text += content.text

                # Extract references
                if hasattr(content, "annotations"):
                    for ann in content.annotations:
                        if ann.type == "url_citation":
                            references.append({
                                "title": ann.title,
                                "url": ann.url
                            })

    # Deduplicate references by URL
    references = {ref["url"]: ref for ref in references}.values()

    return assistant_text.strip(), list(references)

# --------------------------------------------------
# API Endpoint
# --------------------------------------------------
@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        # 1. Handle Conversation ID
        # If the frontend didn't send one, create a new conversation
        current_conversation_id = request.conversation_id
        if not current_conversation_id:
            conversation = openai_client.conversations.create()
            current_conversation_id = conversation.id
            logging.info(f"Created new conversation: {current_conversation_id}")

        # 2. Call Azure AI Agent
        # Note: We don't need to manually append 'user' messages to a list like in Streamlit;
        # The Azure Agent service usually handles context via the conversation_id.
        response = openai_client.responses.create(
            conversation=current_conversation_id,
            input=request.message,
            extra_body={
                "agent_reference": {
                    "type": "agent_reference",
                    "name": agent_name
                }
            }
        )

        assistant_text, references = extract_text_and_references(response)
        assistant_text_html = markdown.markdown(
            assistant_text
        )

        # 3. Return result to Frontend
        return ChatResponse(
            response_text=assistant_text_html,
            references=references,
            conversation_id=current_conversation_id
        )

    except Exception as e:
        logging.info(f"Error processing request: {e}")
        raise HTTPException(status_code=500, detail=str(e))