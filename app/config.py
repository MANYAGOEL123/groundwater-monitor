from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str
    api_base_url: str = "http://localhost:8000"
    anomaly_check_interval_minutes: int = 15
    battery_low_threshold: float = 20
    water_level_min: float = 0
    water_level_max: float = 50
    missing_data_hours: int = 8
    zscore_threshold: float = 3.0
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    alert_email_to: str = ""
    anthropic_api_key: str = ""
    ingestion_api_key: str = "dev-key-change-me"
    flatline_repeat_count: int = 5

    model_config = SettingsConfigDict(env_file=".env")

settings = Settings()
