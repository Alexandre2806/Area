import base64
import re
from email.message import EmailMessage

import httpx2

from app.connectors.base import Context, Param, Reaction, Service
from app.db.session import SessionLocal
from app.oauth.tokens import get_access_token

OAUTH_ACCOUNT = "google"
SEND_URL = "https://gmail.googleapis.com/gmail/v1/users/me/messages/send"
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def build_message(to: str, subject: str, body: str) -> str:
    message = EmailMessage()
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    return base64.urlsafe_b64encode(message.as_bytes()).decode()


def send(token: str, raw: str) -> None:
    response = httpx2.post(SEND_URL, json={"raw": raw}, headers={"Authorization": f"Bearer {token}"}, timeout=10)
    if response.status_code >= 400:
        raise RuntimeError(f"Gmail answered {response.status_code}")


class SendMail(Reaction):
    name = "send_mail"
    description = "Envoie un mail depuis le compte Gmail de l'utilisateur"
    params = (
        Param("to", "string", "Adresse du destinataire"),
        Param("subject", "string", "Sujet"),
        Param("body", "string", "Texte du mail"),
    )

    def execute(self, values: dict, context: Context) -> None:
        to = values["to"].strip()
        if not EMAIL_PATTERN.match(to):
            raise ValueError(f"invalid recipient: {to}")
        raw = build_message(to, values["subject"], values["body"])
        with SessionLocal() as session:
            token = get_access_token(session, context.user_id, OAUTH_ACCOUNT)
        send(token, raw)


service = Service(name="gmail", description="Gmail", oauth=OAUTH_ACCOUNT, reactions=(SendMail(),))
