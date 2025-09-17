"""Command Line Interface for Research Agent."""

import typer
from pathlib import Path
from typing import Optional

from research_agent import __version__
from research_agent.config import (
    settings,
    load_config,
    save_config,
    get_default_config_file,
)
from research_agent.logging import setup_logging, get_logger
from research_agent.research import run_research_sync

setup_logging()
logger = get_logger(__name__)

app = typer.Typer(
    name="research-agent",
    help="AI-powered research assistance CLI",
    add_completion=False,
)


@app.callback()
def callback(
    config_file: Optional[Path] = typer.Option(
        None, "--config", "-c", help="Path to configuration file"
    ),
    verbose: bool = typer.Option(
        False, "--verbose", "-v", help="Enable verbose output"
    ),
):
    """Research Agent CLI"""
    if config_file:
        load_config(config_file)
    else:
        default_config = get_default_config_file()
        if default_config.exists():
            load_config(default_config)

    if verbose:
        setup_logging(level="DEBUG")


@app.command()
def version():
    """Show version information."""
    typer.echo(f"Research Agent v{__version__}")
    logger.info("Version command executed", version=__version__)


@app.command()
def search(
    query: str = typer.Argument(..., help="Research query"),
    output: Optional[Path] = typer.Option(
        None, "--output", "-o", help="Output file path"
    ),
    model: Optional[str] = typer.Option(None, "--model", "-m", help="AI model to use"),
):
    """Run AI-powered research on a given topic."""
    logger.info(
        "Starting research",
        query=query,
        output=str(output) if output else None,
        model=model,
    )

    if not settings.google_api_key:
        logger.error("Google API key not configured")
        typer.echo(
            "❌ Error: Google API key not configured. Set GEMINI_API_KEY environment variable.",
            err=True,
        )
        raise typer.Exit(1)

    try:
        typer.echo(f"🔍 Researching: {query}")
        typer.echo("🤖 Starting multi-agent research workflow...")

        # Override model if specified
        if model:
            original_model = settings.research.model
            settings.research.model = model

        # Run the research workflow
        results = run_research_sync(query, output)

        typer.echo("✅ Research completed successfully!")

        # Always show the report content in terminal (unless it's the error message)
        report_content = results.get("report_content", "")
        if report_content and "could not be retrieved" not in report_content:
            typer.echo("\n📄 Final Report:")
            typer.echo("-" * 50)
            typer.echo(report_content)
            typer.echo("-" * 50)
        elif report_content and "could not be retrieved" in report_content:
            typer.echo(f"\n❌ {report_content}")
        else:
            typer.echo("\n⚠️  No report content was generated.")

        if output:
            typer.echo(f"💾 Full results saved to: {output}")
            typer.echo(
                "   (Detailed results including all events are saved to the file)"
            )
        else:
            typer.echo(
                "💡 Tip: Use --output filename.md to save detailed results to a file"
            )

        logger.info("Research completed", events_count=len(results["events"]))

    except ValueError as e:
        if "Google API key" in str(e):
            logger.error("API key missing", error=str(e))
            typer.echo(
                "❌ Error: Google API key is required. Please set the GEMINI_API_KEY environment variable.",
                err=True,
            )
            typer.echo(
                "   Example: export GEMINI_API_KEY='your-api-key-here'",
                err=True,
            )
        else:
            logger.error("Configuration error", error=str(e))
            typer.echo(f"❌ Configuration error: {e}", err=True)
        raise typer.Exit(1)

    except Exception as e:
        logger.error("Research failed", error=str(e))
        typer.echo(f"❌ Error during research: {e}", err=True)
        raise typer.Exit(1)

    finally:
        if model:
            try:
                settings.research.model = original_model
            except NameError:
                pass


@app.command()
def config(
    show: bool = typer.Option(False, "--show", help="Show current configuration"),
    set_model: Optional[str] = typer.Option(
        None, "--set-model", help="Set default AI model"
    ),
    save: bool = typer.Option(False, "--save", help="Save configuration to file"),
):
    """Manage configuration settings."""
    logger.info("Config command executed", show=show, set_model=bool(set_model))

    try:
        if show:
            typer.echo("🔧 Current Configuration:")
            typer.echo(f"  Debug Mode: {settings.debug}")
            typer.echo(f"  Default Model: {settings.research.model}")
            typer.echo(f"  Max Tokens: {settings.research.max_tokens}")
            typer.echo(f"  Temperature: {settings.research.temperature}")
            typer.echo(f"  Timeout: {settings.research.timeout}")
            typer.echo(f"  Log Level: {settings.logging.level}")

            api_configured = bool(settings.google_api_key)
            typer.echo(
                f"  Gemini API Key: {'✅ Configured' if api_configured else '❌ Not configured'}"
            )
            if not api_configured:
                typer.echo("    Set with: export GEMINI_API_KEY='your-key'")

        elif set_model:
            settings.research.model = set_model
            typer.echo(f"✅ Default model set to: {set_model}")
            logger.info("Default model updated", model=set_model)

        elif save:
            config_path = get_default_config_file()
            save_config(config_path)
            typer.echo(f"💾 Configuration saved to: {config_path}")
            logger.info("Configuration saved", path=str(config_path))

        else:
            typer.echo("💡 Use --show to display config")
            typer.echo("   Use --set-model to set default model")
            typer.echo("   Use --save to save current config")

    except Exception as e:
        logger.error("Config command failed", error=str(e))
        typer.echo(f"❌ Error managing configuration: {e}", err=True)
        raise typer.Exit(1)


def main():
    """Entry point for the CLI."""
    try:
        app()
    except KeyboardInterrupt:
        logger.info("Application interrupted by user")
        typer.echo("\n👋 Goodbye!")
    except Exception as e:
        logger.error("Unexpected error", error=str(e))
        typer.echo(f"❌ Unexpected error: {e}", err=True)
        raise typer.Exit(1)


if __name__ == "__main__":
    main()
