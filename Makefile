.PHONY: help setup test test-unit test-property test-integration coverage lint format clean deploy destroy

help:
	@echo "TrustChain Development Commands"
	@echo "================================"
	@echo "setup              - Set up development environment"
	@echo "test               - Run all tests"
	@echo "test-unit          - Run unit tests only"
	@echo "test-property      - Run property-based tests only"
	@echo "test-integration   - Run integration tests only"
	@echo "coverage           - Run tests with coverage report"
	@echo "lint               - Run linting checks"
	@echo "format             - Format code with black"
	@echo "clean              - Clean up generated files"
	@echo "deploy             - Deploy infrastructure to AWS"
	@echo "destroy            - Destroy AWS infrastructure"

setup:
	@bash setup.sh

test:
	@pytest tests/

test-unit:
	@pytest tests/ -m unit

test-property:
	@pytest tests/ -m property

test-integration:
	@pytest tests/ -m integration

coverage:
	@pytest --cov=src --cov-report=html --cov-report=term tests/
	@echo "Coverage report generated in htmlcov/index.html"

lint:
	@echo "Running flake8..."
	@flake8 src/ tests/
	@echo "Running mypy..."
	@mypy src/

format:
	@echo "Formatting code with black..."
	@black src/ tests/ infrastructure/

clean:
	@echo "Cleaning up..."
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	@rm -rf .pytest_cache .coverage htmlcov/ dist/ build/
	@rm -rf infrastructure/cdk.out
	@echo "Clean complete"

deploy:
	@echo "Deploying infrastructure..."
	@cd infrastructure && cdk deploy

destroy:
	@echo "WARNING: This will destroy all AWS resources!"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		cd infrastructure && cdk destroy; \
	fi
