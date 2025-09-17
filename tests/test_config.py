"""Tests for configuration functionality."""

import pytest
from pathlib import Path
from unittest.mock import patch, mock_open

from research_agent.config import (
    Settings,
    APIConfig,
    LoggingConfig,
    ResearchConfig,
    load_config,
    save_config,
    get_config_dir,
    get_default_config_file,
)


class TestConfig:
    """Test configuration functionality."""

    def test_default_settings(self):
        """Test default settings values."""
        settings = Settings()

        assert settings.debug is False
        assert settings.research.model == "gemini-pro"
        assert settings.research.max_tokens == 4096
        assert settings.research.temperature == 0.7
        assert settings.logging.level == "INFO"

    def test_api_config(self):
        """Test API configuration."""
        api_config = APIConfig(google_api_key="test-key")

        assert api_config.google_api_key.get_secret_value() == "test-key"
        assert api_config.openai_api_key is None

    def test_logging_config(self):
        """Test logging configuration."""
        logging_config = LoggingConfig(level="DEBUG", file_path=Path("test.log"))

        assert logging_config.level == "DEBUG"
        assert logging_config.file_path == Path("test.log")

    def test_research_config(self):
        """Test research configuration."""
        research_config = ResearchConfig(
            max_tokens=2048, temperature=0.5, model="gpt-4"
        )

        assert research_config.max_tokens == 2048
        assert research_config.temperature == 0.5
        assert research_config.model == "gpt-4"

    def test_load_config_yaml(self, tmp_path):
        """Test loading YAML configuration."""
        config_file = tmp_path / "config.yaml"
        config_content = """
        debug: true
        research:
          model: "gpt-4"
          max_tokens: 2048
        logging:
          level: "DEBUG"
        """

        config_file.write_text(config_content)

        with patch("research_agent.config.settings", new_callable=lambda: Settings()):
            loaded_settings = load_config(config_file)

            assert loaded_settings.debug is True
            assert loaded_settings.research.model == "gpt-4"
            assert loaded_settings.research.max_tokens == 2048
            assert loaded_settings.logging.level == "DEBUG"

    def test_load_config_json(self, tmp_path):
        """Test loading JSON configuration."""
        config_file = tmp_path / "config.json"
        config_content = """{
            "debug": true,
            "research": {
                "model": "claude-3",
                "temperature": 0.8
            }
        }"""

        config_file.write_text(config_content)

        with patch("research_agent.config.settings", new_callable=lambda: Settings()):
            loaded_settings = load_config(config_file)

            assert loaded_settings.debug is True
            assert loaded_settings.research.model == "claude-3"
            assert loaded_settings.research.temperature == 0.8

    def test_load_config_unsupported_format(self, tmp_path):
        """Test loading unsupported configuration format."""
        config_file = tmp_path / "config.txt"
        config_file.write_text("invalid format")

        with pytest.raises(ValueError, match="Unsupported config file format"):
            load_config(config_file)

    def test_save_config_yaml(self, tmp_path):
        """Test saving YAML configuration."""
        config_file = tmp_path / "config.yaml"
        settings = Settings(debug=True, research=ResearchConfig(model="test-model"))

        save_config(config_file, settings)

        assert config_file.exists()
        content = config_file.read_text()
        assert "debug: true" in content
        assert "model: test-model" in content

    def test_save_config_json(self, tmp_path):
        """Test saving JSON configuration."""
        config_file = tmp_path / "config.json"
        settings = Settings(debug=True, research=ResearchConfig(model="test-model"))

        save_config(config_file, settings)

        assert config_file.exists()
        content = config_file.read_text()
        assert '"debug": true' in content
        assert '"model": "test-model"' in content

    def test_get_config_dir(self):
        """Test getting configuration directory."""
        config_dir = get_config_dir()

        assert config_dir.name == "research-agent"
        assert config_dir.parent.name == ".config"
        assert config_dir.exists()

    def test_get_default_config_file(self):
        """Test getting default configuration file."""
        config_file = get_default_config_file()

        assert config_file.name == "config.yaml"
        assert config_file.parent.name == "research-agent"
        assert str(config_file).endswith("research-agent/config.yaml")

    @patch.dict("os.environ", {"RESEARCH_AGENT_DEBUG": "true"})
    def test_environment_variables(self):
        """Test loading configuration from environment variables."""
        settings = Settings()

        assert settings.debug is True

    @patch.dict(
        "os.environ",
        {
            "RESEARCH_AGENT_RESEARCH__MODEL": "env-model",
            "RESEARCH_AGENT_RESEARCH__MAX_TOKENS": "1024",
        },
    )
    def test_nested_environment_variables(self):
        """Test loading nested configuration from environment variables."""
        settings = Settings()

        assert settings.research.model == "env-model"
        assert settings.research.max_tokens == 1024
