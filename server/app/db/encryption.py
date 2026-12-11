import base64
import binascii
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

from app import settings

PREFIX = "v1:"
NONCE_SIZE = 12


class TokenDecryptionError(Exception):
    pass


def get_key() -> bytes:
    try:
        key = base64.urlsafe_b64decode(settings.TOKEN_ENCRYPTION_KEY)
    except (binascii.Error, ValueError):
        key = b""
    if len(key) != 32:
        raise RuntimeError("TOKEN_ENCRYPTION_KEY must be set to 32 bytes encoded in base64")
    return key


def encrypt(plaintext: str) -> str:
    nonce = os.urandom(NONCE_SIZE)
    ciphertext = AESGCM(get_key()).encrypt(nonce, plaintext.encode(), None)
    return PREFIX + base64.urlsafe_b64encode(nonce + ciphertext).decode()


def decrypt(stored: str) -> str:
    if not stored.startswith(PREFIX):
        raise TokenDecryptionError("token is not encrypted")
    try:
        data = base64.urlsafe_b64decode(stored.removeprefix(PREFIX))
        nonce, ciphertext = data[:NONCE_SIZE], data[NONCE_SIZE:]
        return AESGCM(get_key()).decrypt(nonce, ciphertext, None).decode()
    except (binascii.Error, ValueError, InvalidTag) as error:
        raise TokenDecryptionError("token was modified or the key is wrong") from error


class EncryptedText(TypeDecorator):
    impl = Text
    cache_ok = True

    def process_bind_param(self, value: str | None, dialect) -> str | None:
        if value is None:
            return None
        return encrypt(value)

    def process_result_value(self, value: str | None, dialect) -> str | None:
        if value is None:
            return None
        return decrypt(value)
