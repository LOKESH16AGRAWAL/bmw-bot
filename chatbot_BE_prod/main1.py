import logging
import markdown
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient

# --------------------------------------------------
# App Initialization
# --------------------------------------------------
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --------------------------------------------------
# Azure Config
# --------------------------------------------------
PROJECT_ENDPOINT = "https://ssaiaz.services.ai.azure.com/api/projects/ssaiaz-project"
AGENT_NAME = "HR-agent"
AGENT_VERSION = "10"

project_client = AIProjectClient(
    endpoint=PROJECT_ENDPOINT,
    credential=DefaultAzureCredential()
)

openai_client = project_client.get_openai_client()

# --------------------------------------------------
# Models
# --------------------------------------------------
class Reference(BaseModel):
    title: str
    url: str

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    response_text: str
    references: Optional[List[Reference]] = None
    conversation_id: str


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
# API
# --------------------------------------------------
@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        # 🔹 Step 1: Create or reuse conversation
        conversation_id = request.conversation_id
        # 🔴 Validate conversation_id
        if not conversation_id or not conversation_id.startswith("conv_"):
            conversation = openai_client.conversations.create()
            conversation_id = conversation.id
            logging.info(f"Created new conversation: {conversation_id}")

        
        # if not conversation_id:
        #     conversation = openai_client.conversations.create()
        #     conversation_id = conversation.id
        #     logging.info(f"New conversation created: {conversation_id}")

        # 🔹 Step 2: Send message with memory
        response = openai_client.responses.create(
            conversation=conversation_id,
            input=request.message,
            extra_body={
                "agent_reference": {
                    "type": "agent_reference",
                    "name": AGENT_NAME,
                    "version": AGENT_VERSION
                }
            }
        )

        # # 🔹 Step 3: Extract response
        # assistant_text = response.output_text
        # assistant_html = markdown.markdown(assistant_text)

        # return ChatResponse(
        #     response_text=assistant_html,
        #     conversation_id=conversation_id
        # )
        assistant_text, references = extract_text_and_references(response)
        assistant_text_html = markdown.markdown(
            assistant_text
        )

        # 3. Return result to Frontend
        return ChatResponse(
            response_text=assistant_text_html,
            references=references,
            conversation_id=conversation_id
        )

    except Exception as e:
        logging.error(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    










# import os
# import logging
# import markdown
# from fastapi import FastAPI, HTTPException
# from fastapi.middleware.cors import CORSMiddleware
# from pydantic import BaseModel
# from typing import Optional

# from azure.identity import DefaultAzureCredential
# from azure.ai.projects import AIProjectClient

# # --------------------------------------------------
# # App Initialization
# # --------------------------------------------------
# app = FastAPI()

# # Enable CORS (for frontend connection)
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],  # Change in production
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # --------------------------------------------------
# # Azure AI Foundry Configuration
# # --------------------------------------------------
# PROJECT_ENDPOINT = "https://ssaiaz.services.ai.azure.com/api/projects/ssaiaz-project"
# AGENT_NAME = "HR-agent"
# AGENT_VERSION = "2"

# try:
#     project_client = AIProjectClient(
#         endpoint=PROJECT_ENDPOINT,
#         credential=DefaultAzureCredential()
#     )

#     openai_client = project_client.get_openai_client()
#     logging.info("✅ Azure AI Client Initialized")

# except Exception as e:
#     logging.error(f"❌ Azure Client Initialization Failed: {e}")


# # --------------------------------------------------
# # Request & Response Models
# # --------------------------------------------------
# class ChatRequest(BaseModel):
#     message: str


# class ChatResponse(BaseModel):
#     response_text: str


# # --------------------------------------------------
# # API Endpoint
# # --------------------------------------------------
# @app.post("/api/chat", response_model=ChatResponse)
# async def chat(request: ChatRequest):
#     try:
#         # Call your Azure AI Agent
#         response = openai_client.responses.create(
#             input=[
#                 {
#                     "role": "user",
#                     "content": request.message
#                 }
#             ],
#             extra_body={
#                 "agent_reference": {
#                     "type": "agent_reference",
#                     "name": AGENT_NAME,
#                     "version": AGENT_VERSION
#                 }
#             }
#         )

#         # Extract plain text response
#         assistant_text = response.output_text

#         # Convert to HTML (optional for frontend)
#         assistant_html = markdown.markdown(assistant_text)

#         return ChatResponse(response_text=assistant_html)

#     except Exception as e:
#         logging.error(f"Error: {e}")
#         raise HTTPException(status_code=500, detail=str(e))


