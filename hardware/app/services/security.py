from datetime import datetime, timedelta, timezone
import secrets

from jose import jwt, JWTError
from passlib.context import CryptContext

from app.config import settings


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Wandelt Klartext-Passwort in einen sicheren Hash um."""
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Prüft, ob Klartext-Passwort zum Hash passt."""
    return pwd_context.verify(plain, hashed)


def create_access_token(user_id: int) -> str:
    """Erstellt ein JWT mit der User-ID drin."""
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {
        "sub": str(user_id),
        "exp": expire,
    }
    return jwt.encode(
        payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM
    )


def decode_access_token(token: str) -> int | None:
    """Liest die User-ID aus einem JWT. None bei Fehler."""
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
        return int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        return None


def generate_device_token() -> str:
    """Erzeugt einen zufälligen geheimen Token für ein ESP32-Gerät."""
    return secrets.token_urlsafe(32)