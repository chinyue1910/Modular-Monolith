from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from smtplib import SMTP

from fastapi import BackgroundTasks
from jinja2 import Environment, FileSystemLoader

from ...application.providers import EmailProvider


class SMTPEmailProvider(EmailProvider):
    def __init__(
        self,
        background_tasks: BackgroundTasks,
        host: str,
        port: int,
        user: str,
        password: str,
    ):
        self._background_tasks = background_tasks
        self._host = host
        self._port = port
        self._user = user
        self._password = password
        self._env = Environment(loader=FileSystemLoader(Path(__file__).parents[1] / "templates"))

    def _send_email(
        self, to: str, subject: str, email_template: EmailProvider.EmailTemplate, **kwargs
    ) -> None:
        template = self._env.get_template(f"{email_template.value}.html")
        html_content = template.render(**kwargs)

        with SMTP(self._host, self._port) as smtp:
            try:
                smtp.ehlo()
                smtp.starttls()
                smtp.login(self._user, self._password)
                content = MIMEMultipart()
                content["subject"] = subject
                content["from"] = self._user
                content["to"] = to
                content.attach(MIMEText(html_content, "html"))
                smtp.send_message(content)
            except Exception as ex:
                raise Exception(f"Failed to send email: {ex}") from ex

    def send_email(
        self, to: str, subject: str, email_template: EmailProvider.EmailTemplate, **kwargs
    ):
        self._background_tasks.add_task(self._send_email, to, subject, email_template, **kwargs)
