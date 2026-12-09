import logging
import smtplib
from email.message import EmailMessage

from app import settings

logger = logging.getLogger("area.mail")


def send_mail(to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = settings.MAIL_FROM
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException) as error:
        logger.error("mail to %s not sent: %s", to, error)


def send_confirmation(to: str, token: str) -> None:
    link = f"{settings.PUBLIC_URL}/auth/confirm?token={token}"
    body = (
        "Bienvenue sur AREA !\n\n"
        f"Confirme ton adresse en ouvrant ce lien :\n{link}\n\n"
        f"Ce lien expire dans {settings.CONFIRM_TOKEN_HOURS} h."
    )
    send_mail(to, "Confirme ton compte AREA", body)
