from dataclasses import dataclass


@dataclass(kw_only=True)
class BusinessRule:

    _message: str = "Business rule is broken"

    def get_message(self) -> str:
        return self._message

    def is_broken(self) -> bool: ...
