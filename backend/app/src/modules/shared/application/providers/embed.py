from abc import ABC, abstractmethod


class EmbedProvider(ABC):
    @abstractmethod
    def embed(self, content: str, output_dimensionality: int = 768) -> list[float]: ...
