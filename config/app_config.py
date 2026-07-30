import os
from dotenv import load_dotenv
from openai import AsyncOpenAI


class AppConfig:
    """Singleton configuration manager for ROYCREW (LM Studio backend)."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True

        load_dotenv()

        # LM Studio serves an OpenAI-compatible API locally
        self.base_url = os.getenv("LM_STUDIO_BASE_URL", "http://localhost:1234/v1")
        self.api_key = os.getenv("LM_STUDIO_API_KEY", "lm-studio")
        self.model_name = os.getenv("MODEL_NAME", "qwen2.5-7b-instruct-1m")
        self.embedding_model = os.getenv("EMBEDDING_MODEL", "nomic-embed-text-v1.5")

        # Point the OpenAI client at LM Studio's local server
        self.client = AsyncOpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
        )

    def get_client(self) -> AsyncOpenAI:
        return self.client

    def get_model(self) -> str:
        return self.model_name

    def get_embedding_model(self) -> str:
        return self.embedding_model

    def get_base_url(self) -> str:
        return self.base_url
