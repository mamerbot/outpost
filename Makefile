.PHONY: help install lint test run clean format fmt-check docker-build docker-up docker-down

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-18s %s\n", $$1, $$2}'

install: ## Install dependencies (including dev)
	uv sync --dev

install-prod: ## Install production dependencies only
	uv sync

lint: ## Run ruff lint
	uv run ruff check src/ tests/

lint-fix: ## Auto-fix ruff lint issues
	uv run ruff check src/ tests/ --fix

format: ## Format code with ruff
	uv run ruff format src/ tests/

fmt-check: ## Check formatting without modifying files
	uv run ruff format src/ tests/ --check

test: ## Run pytest
	uv run pytest tests/ -v --tb=short

test-cov: ## Run pytest with coverage
	uv run pytest tests/ -v --cov=outpost --cov-report=term-missing --cov-report=html

run: ## Start the Gradio web UI
	uv run outpost serve --port 7860

clean: ## Remove build artifacts
	rm -rf build/ dist/ src/outpost.egg-info/ .pytest_cache/ .ruff_cache/ htmlcov/ .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

docker-build: ## Build Docker image
	docker build -t outpost:latest .

docker-up: ## Start containers
	docker compose up -d

docker-down: ## Stop containers
	docker compose down

docker-logs: ## View container logs
	docker compose logs -f
