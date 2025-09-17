"""Configuration management for Research Agent."""

import os
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class APIConfig(BaseModel):
    """API-related configuration."""

    google_api_key: Optional[str] = Field(
        default=None, description="Google API key for Gemini"
    )


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: str = Field(default="INFO", description="Logging level")
    format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log format",
    )
    file_path: Optional[Path] = Field(default=None, description="Log file path")


class ResearchConfig(BaseModel):
    """Research-specific configuration."""

    max_tokens: int = Field(default=4096, description="Maximum tokens for responses")
    temperature: float = Field(default=0.2, description="Temperature for AI responses")
    model: str = Field(default="gemini-2.5-pro", description="Default AI model")
    timeout: int = Field(default=30, description="Request timeout in seconds")


class Settings(BaseSettings):
    """Main application settings."""

    google_api_key: Optional[str] = Field(
        default=os.getenv("GEMINI_API_KEY"),
        description="Google API key for Gemini",
    )

    logging: LoggingConfig = Field(default_factory=LoggingConfig)

    research: ResearchConfig = Field(default_factory=ResearchConfig)

    debug: bool = Field(default=False, description="Enable debug mode")
    config_file: Optional[Path] = Field(default=None, description="Path to config file")

    @property
    def api(self) -> APIConfig:
        """Get API configuration."""
        return APIConfig(google_api_key=self.google_api_key)

    class Config:
        """Pydantic configuration."""

        env_file = ".env"
        env_file_encoding = "utf-8"
        env_prefix = "RESEARCH_AGENT_"
        case_sensitive = False

        @classmethod
        def customise_sources(cls, init_settings, env_settings, file_secret_settings):
            """Customize settings sources priority."""
            return (
                init_settings,
                env_settings,
                file_secret_settings,
            )


settings = Settings()


def load_config(config_file: Optional[Path] = None) -> Settings:
    """Load configuration from file and environment.

    Args:
        config_file: Path to configuration file

    Returns:
        Settings instance with loaded configuration
    """
    global settings

    if config_file and config_file.exists():
        import json
        import yaml

        if config_file.suffix.lower() in [".yaml", ".yml"]:
            with open(config_file, "r") as f:
                file_config = yaml.safe_load(f)
        elif config_file.suffix.lower() == ".json":
            with open(config_file, "r") as f:
                file_config = json.load(f)
        else:
            raise ValueError(f"Unsupported config file format: {config_file.suffix}")

        settings = Settings(**file_config)

    return settings


def save_config(config_file: Path, settings_obj: Optional[Settings] = None) -> None:
    """Save configuration to file.

    Args:
        config_file: Path to save configuration
        settings_obj: Settings to save (uses global if None)
    """
    if settings_obj is None:
        settings_obj = settings

    import json
    import yaml

    config_dict = settings_obj.dict()

    if config_file.suffix.lower() in [".yaml", ".yml"]:
        import yaml

        with open(config_file, "w") as f:
            yaml.dump(config_dict, f, default_flow_style=False)
    elif config_file.suffix.lower() == ".json":
        with open(config_file, "w") as f:
            json.dump(config_dict, f, indent=2)
    else:
        raise ValueError(f"Unsupported config file format: {config_file.suffix}")


def get_config_dir() -> Path:
    """Get the configuration directory.

    Returns:
        Path to configuration directory
    """
    config_dir = Path.home() / ".config" / "research-agent"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir


def get_default_config_file() -> Path:
    """Get the default configuration file path.

    Returns:
        Path to default config file
    """
    return get_config_dir() / "config.yaml"
