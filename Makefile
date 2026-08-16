SHELL := /bin/sh
PYTHON ?= python3
VENV := .venv
VENV_PYTHON := $(VENV)/bin/python
NPM ?= npm

.DEFAULT_GOAL := help

.PHONY: help bootstrap install backend-install frontend-install data-fixture data-validate openapi contract-check dev backend-dev frontend-dev test test-unit test-contract test-integration test-e2e-fixture test-e2e backend-test frontend-test typecheck lint build clean

help:
	@echo "Radar do 9 — comandos locais"
	@echo "  make bootstrap         Instala dependências travadas"
	@echo "  make install           Instala dependências Python e Node"
	@echo "  make data-fixture      Gera a fixture publicada determinística"
	@echo "  make data-validate     Valida fixture, manifesto e artefatos"
	@echo "  make openapi           Regenera o contrato OpenAPI versionado"
	@echo "  make contract-check    Verifica OpenAPI e contrato de dados"
	@echo "  make dev               Exibe os dois comandos de desenvolvimento"
	@echo "  make backend-dev       Inicia a API FastAPI"
	@echo "  make frontend-dev      Inicia o frontend Next.js"
	@echo "  make test              Executa testes de backend e frontend"
	@echo "  make test-e2e-fixture  Executa o E2E do frontend com API controlada"
	@echo "  make lint              Executa verificações estáticas"
	@echo "  make typecheck         Verifica os tipos do frontend"
	@echo "  make build             Gera o build do frontend"

bootstrap: install

install: backend-install frontend-install

backend-install:
	$(PYTHON) -m venv $(VENV)
	$(VENV_PYTHON) -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt

frontend-install:
	cd frontend && $(NPM) ci

data-fixture:
	$(VENV_PYTHON) scripts/run_pipeline.py

data-validate:
	$(VENV_PYTHON) scripts/validate_data.py

openapi:
	$(VENV_PYTHON) scripts/export_openapi.py

contract-check:
	$(VENV_PYTHON) -m pytest -q tests/backend/test_openapi_artifact.py tests/backend/test_published_dataset_api.py tests/data

dev:
	@echo "Execute em terminais separados:"
	@echo "  make backend-dev"
	@echo "  make frontend-dev"

backend-dev:
	$(VENV_PYTHON) -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000

frontend-dev:
	cd frontend && $(NPM) run dev

test: backend-test frontend-test

test-unit: backend-test

test-contract: data-validate contract-check

test-integration:
	$(VENV_PYTHON) -m pytest -q tests/backend/test_published_dataset_api.py

test-e2e-fixture: frontend-test

test-e2e: frontend-test

backend-test:
	$(VENV_PYTHON) -m pytest

frontend-test:
	cd frontend && $(NPM) run test

typecheck:
	cd frontend && $(NPM) run typecheck

lint:
	$(VENV_PYTHON) -m compileall -q backend
	cd frontend && $(NPM) run lint
	$(MAKE) typecheck

build:
	cd frontend && $(NPM) run build

clean:
	@echo "Artefatos não são removidos automaticamente. Consulte docs/runbook.md."
