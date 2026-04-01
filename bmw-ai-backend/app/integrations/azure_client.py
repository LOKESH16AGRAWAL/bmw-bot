from azure.identity import DefaultAzureCredential
from azure.ai.projects import AIProjectClient
from app.core.config import settings

class AzureClient:
    def __init__(self):
        self.project_client = AIProjectClient(
            endpoint=settings.PROJECT_ENDPOINT,
            credential=DefaultAzureCredential()
        )
        self.openai_client = self.project_client.get_openai_client()

    def get_client(self):
        return self.openai_client