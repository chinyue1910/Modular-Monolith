from typing import Protocol


class TextAnalyzer(Protocol):
    def extract_keywords(self, text: str) -> list[str]:
        raise NotImplementedError()
