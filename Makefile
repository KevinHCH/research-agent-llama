.PHONY: help install install-dev clean test test-cov test-fast lint format mypy check-all build publish docs docs-serve pre-commit setup-dev run version

# Default target
help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-20s\033[0m %s\n", $$1, $$2}'

# Installation
install: ## Install the package
	uv pip install -e .

install-dev: ## Install the package with development dependencies
	uv pip install -e ".[dev]"

install-docs: ## Install documentation dependencies
	uv pip install -e ".[docs]"

# Cleaning
clean: ## Clean up build artifacts and cache
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf __pycache__/
	rm -rf **/__pycache__/
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete

clean-all: clean ## Clean everything including virtual environments
	rm -rf .venv/
	rm -rf venv/
	rm -rf .env/

# Testing
test: ## Run all tests
	pytest

test-cov: ## Run tests with coverage
	pytest --cov=research_agent --cov-report=html --cov-report=term-missing

test-fast: ## Run tests without coverage (faster)
	pytest -x --disable-warnings

test-verbose: ## Run tests with verbose output
	pytest -v

test-integration: ## Run integration tests only
	pytest -m integration

test-unit: ## Run unit tests only
	pytest -m unit

# Code Quality
lint: ## Run all linters
	flake8 .
	black --check --diff .
	isort --check-only --diff .

format: ## Format code with black and isort
	black .
	isort .

mypy: ## Run mypy type checking
	mypy .

check-all: lint mypy test ## Run all quality checks

# Pre-commit
pre-commit: ## Run pre-commit on all files
	pre-commit run --all-files

pre-commit-install: ## Install pre-commit hooks
	pre-commit install

# Building and Publishing
build: clean ## Build the package
	python -m build

publish-test: build ## Publish to test PyPI
	twine upload --repository testpypi dist/*

publish: build ## Publish to PyPI
	twine upload dist/*

# Documentation
docs: ## Build documentation
	sphinx-build -b html docs/ docs/_build/html

docs-serve: docs ## Serve documentation locally
	cd docs/_build/html && python -m http.server 8000

docs-autobuild: ## Auto-rebuild documentation on changes
	sphinx-autobuild docs/ docs/_build/html

# Development Setup
setup-dev: clean install-dev pre-commit-install ## Set up development environment
	@echo "Development environment setup complete!"
	@echo "Run 'make run' to start the CLI"

# Running
run: ## Run the CLI
	python -m research_agent.cli

run-dev: ## Run the CLI in development mode
	python main.py

version: ## Show version
	python -m research_agent.cli version

# Docker (if needed in the future)
docker-build: ## Build Docker image
	docker build -t research-agent .

docker-run: ## Run Docker container
	docker run --rm research-agent

# Git helpers
git-status: ## Show git status
	git status

git-log: ## Show recent git commits
	git log --oneline -10

# Environment
env-create: ## Create virtual environment
	python -m venv .venv

env-activate: ## Show how to activate virtual environment
	@echo "Run: source .venv/bin/activate (Linux/Mac) or .venv\\Scripts\\activate (Windows)"

env-info: ## Show environment information
	which python
	python --version
	uv --version
	uv pip list

# Configuration
config-show: ## Show current configuration
	python -m research_agent.cli config --show

config-init: ## Initialize configuration file
	python -m research_agent.cli config --save

# CI/CD simulation
ci: check-all build ## Simulate CI pipeline locally
	@echo "CI pipeline simulation complete!"

# Quick development cycle
dev: format check-all test-fast ## Development cycle: format, check, test
