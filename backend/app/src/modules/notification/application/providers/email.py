from abc import ABC, abstractmethod


class EmailProvider(ABC):
    @abstractmethod
    def send_email(
        self,
        to: str,
        subject: str,
        message: str | None = None,
        template: str | None = None,
        **kwargs: object,
    ) -> None:
        raise NotImplementedError()
