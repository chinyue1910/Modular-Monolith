from abc import ABC, abstractmethod
from enum import StrEnum


class EmailProvider(ABC):
    class EmailTemplate(StrEnum):
        EMAIL_VERIFICATION = "email_verification"
        OTP_VERIFICATION = "otp_verification"

    @abstractmethod
    def send_email(
        self, to: str, subject: str, email_template: EmailTemplate, **kwargs: object
    ) -> None:
        raise NotImplementedError()
