# Compatibility Matrix

Last updated: 2026-04-12

This project is stable when built with the versions below. Treat this as the source of truth for local setup, CI, and release agents.

## Required Runtime/Build Versions

- Node.js: `>=20.19.4` (recommended: `20.19.4` from `.nvmrc`)
- npm: `>=10`
- Java (Android builds): `22.x`
- Maven (orchestrator): `>=3.9`
- Python (ai-engine): `>=3.11`

## Service-Specific Constraints

- `services/orchestrator`:
  - Build/test: Java 17+ compatible.
  - Local tests may require `-Djacoco.skip=true` on very new JDKs.
- `services/ai-engine`:
  - Tests must run in offline mode (`AI_OFFLINE_MODE=1`) to avoid external provider retries.
- `apps/mobile-app`:
  - Use `npm ci --legacy-peer-deps` due to current peer constraints (`@nozbe/with-observables` vs React 19 typings).
  - Android Gradle commands should run with Java 22:
    - `./gradlew -Dorg.gradle.java.home=/Library/Java/JavaVirtualMachines/jdk-22.jdk/Contents/Home <task>`

## Verification Commands

- Environment preflight:
  - `bash scripts/env-check.sh`
- Backend:
  - `make verify-backend`
- AI engine:
  - `make verify-ai`
- Mobile TS + Android release build:
  - `make verify-mobile`
  - `make verify-android-release`

## Upgrade Policy

- Upgrade windows: once per month, not ad hoc.
- Upgrade order:
  1. Toolchain (Node/Java/Python)
  2. Framework core (Expo/RN/Spring/FastAPI)
  3. Libraries
- Every upgrade PR must include:
  - Updated matrix in this file
  - Passing CI
  - Rollback note in PR description
