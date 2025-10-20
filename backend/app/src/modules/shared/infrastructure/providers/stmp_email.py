from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from smtplib import SMTP

from jinja2 import Environment, FileSystemLoader

from ...application.providers import EmailProvider


class StmpEmailProvider(EmailProvider):
    def __init__(
        self,
        host: str,
        port: int,
        user: str,
        password: str,
    ):
        self.host = host
        self.port = port
        self.user = user
        self.password = password

        self.env = Environment(loader=FileSystemLoader(Path(__file__).parent / "templates"))

    def send_email(
        self, email: str, subject: str, email_template: EmailProvider.EmailTemplate, **kwargs
    ) -> None:
        template = self.env.get_template(f"{email_template.value}.html")
        html_content = template.render(**kwargs)

        with SMTP(self.host, self.port) as smtp:
            try:
                smtp.ehlo()
                smtp.starttls()
                smtp.login(self.user, self.password)
                content = MIMEMultipart()
                content["subject"] = subject
                content["from"] = self.user
                content["to"] = email
                content.attach(MIMEText(html_content, "html"))
                smtp.send_message(content)
            except Exception as ex:
                raise Exception(f"Failed to send email: {ex}") from ex
