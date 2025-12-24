from abc import ABC, abstractmethod
from typing import Literal


class EmailProvider(ABC):
    @abstractmethod
    def send_email(
        self,
        to: str,
        subject: str,
        email_template: Literal["email_verification", "otp_verification"],
        **kwargs: object,
    ) -> None:
        raise NotImplementedError()
