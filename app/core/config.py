"""Application configuration"""

from pydantic_settings import BaseSettings
from typing import Optional, List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    APP_NAME: str = "WhatsApp AI Real Estate Lead Agent"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "change-this-in-production"
    API_PREFIX: str = "/api/v1"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost:5432/whatsapp_leads"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 40

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_PASSWORD: Optional[str] = None

    # WhatsApp (Twilio)
    TWILIO_ACCOUNT_SID: str
    TWILIO_AUTH_TOKEN: str
    TWILIO_WHATSAPP_NUMBER: str
    WHATSAPP_WEBHOOK_URL: str

    # OpenAI
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    OPENAI_MAX_TOKENS: int = 1500
    OPENAI_TEMPERATURE: float = 0.7

    # South African Market
    DEFAULT_CURRENCY: str = "ZAR"
    DEFAULT_TIMEZONE: str = "Africa/Johannesburg"
    DEFAULT_LANGUAGE: str = "en"

    # CRM - HubSpot
    HUBSPOT_API_KEY: Optional[str] = None
    HUBSPOT_PORTAL_ID: Optional[str] = None

    # CRM - Zoho
    ZOHO_CLIENT_ID: Optional[str] = None
    ZOHO_CLIENT_SECRET: Optional[str] = None
    ZOHO_REFRESH_TOKEN: Optional[str] = None
    ZOHO_DATACENTER: str = "com"

    # Google Calendar
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    GOOGLE_CALENDAR_ID: Optional[str] = None

    # POPIA Compliance
    POPIA_CONSENT_REQUIRED: bool = True
    DATA_RETENTION_DAYS: int = 365
    CONSENT_LOG_RETENTION_DAYS: int = 730

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_HOUR: int = 1000

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # Sentry
    SENTRY_DSN: Optional[str] = None

    # Admin
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "change-this-password"

    # Business
    COMPANY_NAME: str = "Your Real Estate Company"
    COMPANY_EMAIL: str = "info@yourcompany.co.za"
    COMPANY_PHONE: str = "+27XXXXXXXXX"
    COMPANY_WEBSITE: str = "https://yourcompany.co.za"

    # Lead Qualification
    MIN_BUDGET: int = 500000
    MAX_BUDGET: int = 50000000
    PROPERTY_TYPES: str = "House,Townhouse,Apartment,Flat,Farm,Commercial"
    PROVINCES: str = "Gauteng,Western Cape,KwaZulu-Natal,Eastern Cape,Free State,Limpopo,Mpumalanga,North West,Northern Cape"

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = ["*"]

    class Config:
        env_file = ".env"
        case_sensitive = True

    @property
    def property_types_list(self) -> List[str]:
        """Get property types as list"""
        return [pt.strip() for pt in self.PROPERTY_TYPES.split(",")]

    @property
    def provinces_list(self) -> List[str]:
        """Get provinces as list"""
        return [p.strip() for p in self.PROVINCES.split(",")]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
