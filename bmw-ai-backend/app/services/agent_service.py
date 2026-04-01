import logging
import markdown
from app.integrations.azure_client import AzureClient
from app.core.config import settings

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

    # Deduplicate references
    references = {ref["url"]: ref for ref in references}.values()

    return assistant_text.strip(), list(references)

class AgentService:
    def __init__(self):
        self.client = AzureClient().get_client()

    def process_chat(self, message: str, conversation_id: str = None, user_name: str = "User"):
        try:
            # Step 1: Create conversation if needed
            if not conversation_id or not conversation_id.startswith("conv_"):
                conversation = self.client.conversations.create()
                conversation_id = conversation.id
                logging.info(f"New conversation created: {conversation_id}")
            personalized_message = f"""
                                    User Name: {user_name}

                                    User Query: {message}

                                    Instruction:
                                    - Always address the user by their name in response
                                    - Keep response natural and professional
                                    - Greet the user by name in the beginning of the response single time if not already done
                                    - Avoid repeating the user name multiple times in the response
                                    """
            # Step 2: Call Azure AI Agent
            response = self.client.responses.create(
                conversation=conversation_id,
                input=personalized_message,
                extra_body={
                    "agent_reference": {
                        "type": "agent_reference",
                        "name": settings.AGENT_NAME,
                        # "version": settings.AGENT_VERSION
                    }
                }
            )

            # Step 3: Format response
            assistant_text, references = extract_text_and_references(response)
            if user_name.lower() not in assistant_text.lower():
                assistant_text = f"{user_name}, {assistant_text}"
            assistant_html = markdown.markdown(assistant_text)

            return assistant_html, conversation_id, references

            # if user_name.lower() not in assistant_text.lower():
            #     assistant_text = f"{user_name}, {assistant_text}"
            # assistant_html = markdown.markdown(assistant_text)

            # return assistant_html, conversation_id

        except Exception as e:
            logging.error(f"Service Error: {e}")
            raise
