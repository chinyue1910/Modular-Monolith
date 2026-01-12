from typing import override

import jieba  # pyright: ignore[reportMissingTypeStubs]

from ...application.providers import TextAnalyzer


class JiebaTextAnalyzer(TextAnalyzer):
    @override
    def extract_keywords(self, text: str) -> list[str]:
        return jieba.lcut(text)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
