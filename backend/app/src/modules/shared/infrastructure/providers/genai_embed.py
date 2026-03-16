from typing import override

from google import genai
from google.genai.types import EmbedContentConfig

from src.config import default_settings

from ...application.providers import EmbedProvider


class GenAIEmbedProvider(EmbedProvider):
    def __init__(self):
        self.client: genai.Client = genai.Client(api_key=default_settings.GEMINI_API_KEY)

    @override
    def embed(self, content: str, output_dimensionality: int = 768) -> list[float]:
        response = self.client.models.embed_content(
            model="gemini-embedding-2-preview",
            contents=content,
            config=EmbedContentConfig(output_dimensionality=output_dimensionality),
        )
        assert response.embeddings is not None and response.embeddings[0].values is not None
        return response.embeddings[0].values
