from pydantic import BaseModel, Field, SecretStr
from typing import Optional

class AppSettings(BaseModel):
    theme: str = Field(default="dark")
    dev_mode: bool = Field(default=False)

class DatabaseSettings(BaseModel):
    db_path: str = Field(default="data/nova.sqlite")

class AISettings(BaseModel):
    provider: str = Field(default="gemini")
    model: str = Field(default="gemini-1.5-flash")
    api_key: Optional[SecretStr] = Field(default=None)

class VoiceSettings(BaseModel):
    wake_word: str = Field(default="hey_nova")
    stt_enabled: bool = Field(default=True)

class LoggingSettings(BaseModel):
    level: str = Field(default="INFO")
    log_directory: str = Field(default="logs/")
    max_size_mb: int = Field(default=10)
    backup_count: int = Field(default=14)
    enable_console: bool = Field(default=True)

class Settings(BaseModel):
    app: AppSettings = Field(default_factory=AppSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    ai: AISettings = Field(default_factory=AISettings)
    voice: VoiceSettings = Field(default_factory=VoiceSettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
