"""Tests for CLI functionality."""

import pytest
from pathlib import Path
from unittest.mock import patch

from research_agent.cli import app
from typer.testing import CliRunner

runner = CliRunner()


class TestCLI:
    """Test CLI commands."""

    def test_version_command(self):
        """Test version command."""
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0
        assert "Research Agent v" in result.stdout

    def test_search_command_no_api_key(self):
        """Test search command without API key configured."""
        with patch("research_agent.cli.settings") as mock_settings:
            mock_settings.google_api_key = None
            result = runner.invoke(app, ["search", "test query"])
            assert result.exit_code == 1
            assert "Google API key not configured" in result.stdout

    def test_search_command_with_output(self):
        """Test search command with output file."""
        with (
            patch("research_agent.cli.settings") as mock_settings,
            patch("research_agent.cli.run_research_sync") as mock_research,
        ):
            mock_settings.google_api_key = "test-key"
            mock_research.return_value = {
                "query": "test query",
                "events": [],
                "final_state": {},
                "report_content": "Test report",
            }
            result = runner.invoke(
                app, ["search", "test query", "--output", "results.txt"]
            )
            assert result.exit_code == 0
            assert "Researching: test query" in result.stdout
            assert "Results saved to: results.txt" in result.stdout

    def test_analyze_command_nonexistent_file(self):
        """Test analyze command with nonexistent file."""
        result = runner.invoke(app, ["analyze", "nonexistent.txt"])
        assert result.exit_code == 1
        assert "Error: File nonexistent.txt does not exist" in result.stdout

    def test_analyze_command_valid_file(self, tmp_path):
        """Test analyze command with valid file."""
        # Create a temporary file
        test_file = tmp_path / "test.txt"
        test_file.write_text("Test content")

        result = runner.invoke(app, ["analyze", str(test_file)])
        assert result.exit_code == 0
        assert f"Analyzing file: {test_file}" in result.stdout
        assert "Analysis functionality coming soon..." in result.stdout

    def test_config_command_show(self):
        """Test config show command."""
        result = runner.invoke(app, ["config", "--show"])
        assert result.exit_code == 0
        assert "Current Configuration:" in result.stdout
        assert "Debug Mode:" in result.stdout
        assert "Default Model:" in result.stdout

    def test_config_command_set_model(self):
        """Test config set-model command."""
        result = runner.invoke(app, ["config", "--set-model", "gpt-4"])
        assert result.exit_code == 0
        assert "Default model set to: gpt-4" in result.stdout

    def test_config_command_help(self):
        """Test config command without arguments."""
        result = runner.invoke(app, ["config"])
        assert result.exit_code == 0
        assert "Use --show to display config" in result.stdout

    def test_verbose_flag(self):
        """Test verbose flag."""
        result = runner.invoke(app, ["--verbose", "version"])
        assert result.exit_code == 0
        assert "Research Agent v" in result.stdout

    def test_help_command(self):
        """Test help command."""
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "AI-powered research assistance CLI" in result.stdout


class TestCLIIntegration:
    """Integration tests for CLI functionality."""

    def test_full_workflow_simulation(self):
        """Test a simulated full workflow."""
        # Test the basic commands work together
        commands = [
            ["version"],
            ["config", "--show"],
        ]

        for cmd in commands:
            result = runner.invoke(app, cmd)
            assert result.exit_code == 0
