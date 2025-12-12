import os
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from smtplib import SMTP
from typing import override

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
        self._background_tasks: BackgroundTasks = background_tasks
        self._host: str = host
        self._port: int = port
        self._user: str = user
        self._password: str = password
        self._env: Environment = Environment(
            loader=FileSystemLoader(f"{os.getcwd()}/app/src/templates")
        )

    def _send_email(
        self, to: str, subject: str, email_template: EmailProvider.EmailTemplate, **kwargs: object
    ) -> None:
        template = self._env.get_template(f"{email_template.value}.html")
        html_content = template.render(**kwargs)

        with SMTP(self._host, self._port) as smtp:
            try:
                _ = smtp.ehlo()
                _ = smtp.starttls()
                _ = smtp.login(self._user, self._password)
                content = MIMEMultipart()
                content["subject"] = subject
                content["from"] = self._user
                content["to"] = to
                content.attach(MIMEText(html_content, "html"))
                _ = smtp.send_message(content)
            except Exception as ex:
                raise Exception(f"Failed to send email: {ex}") from ex

    @override
    def send_email(
        self, to: str, subject: str, email_template: EmailProvider.EmailTemplate, **kwargs: object
    ):
        self._background_tasks.add_task(self._send_email, to, subject, email_template, **kwargs)
