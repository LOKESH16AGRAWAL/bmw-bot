from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_ENDPOINT: str = "https://ssaiaz.services.ai.azure.com/api/projects/ssaiaz-project"
    AGENT_NAME: str = "HR-agent"
    # AGENT_NAME: str = "abc-car-agent"
    # AGENT_VERSION: str = "10"

    class Config:
        env_file = ".env"

settings = Settings()


