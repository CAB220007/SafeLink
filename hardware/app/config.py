from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    DATABASE_URL: str = 'sqlite+aiosqlite:///./sos.db'
    JWT_SECRET: str = 'dev-secret-change-me'
    JWT_ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    TWILIO_SID: str = ''
    TWILIO_TOKEN: str = ''
    TWILIO_NUMBER: str = ''

    MAIL_USERNAME: str = ''
    MAIL_PASSWORD: str = ''
    MAIL_TO: str = ''

    APP_ENV: str = 'dev'


settings = Settings()
