SHELL := /bin/bash

ROOT := $(CURDIR)
JAVA22_HOME ?= /Library/Java/JavaVirtualMachines/jdk-22.jdk/Contents/Home

.PHONY: help env-check verify-backend verify-ai verify-mobile verify-android-release verify-all

help:
	@echo "Targets:"
	@echo "  make env-check              - Validate local toolchain versions"
	@echo "  make verify-backend         - Compile + test orchestrator"
	@echo "  make verify-ai              - Run ai-engine tests in offline mode"
	@echo "  make verify-mobile          - Install deps + TypeScript check"
	@echo "  make verify-android-release - Build Android release APK"
	@echo "  make verify-all             - Run all verification targets"

env-check:
	@bash scripts/env-check.sh

verify-backend:
	cd services/orchestrator && mvn -q -Djacoco.skip=true test

verify-ai:
	cd services/ai-engine && AI_OFFLINE_MODE=1 GEMINI_API_KEY=dummy-key-for-tests GEMINI_MODEL=gemini-2.5-flash python3 -m pytest tests/ -v --tb=short

verify-mobile:
	cd apps/mobile-app && npm ci --legacy-peer-deps
	cd apps/mobile-app && npx tsc --noEmit

verify-android-release:
	cd apps/mobile-app/android && ./gradlew -Dorg.gradle.java.home=$(JAVA22_HOME) assembleRelease

verify-all: env-check verify-backend verify-ai verify-mobile verify-android-release
