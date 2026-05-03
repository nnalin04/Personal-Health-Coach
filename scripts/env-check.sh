#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

fail() {
  echo "[env-check] ERROR: $*" >&2
  exit 1
}

require_cmd() {
  command -v "$1" >/dev/null 2>&1 || fail "Required command not found: $1"
}

ver_ge() {
  # Returns 0 if $1 >= $2
  [ "$(printf '%s\n' "$2" "$1" | sort -V | head -n1)" = "$2" ]
}

echo "[env-check] Checking required tools..."
require_cmd node
require_cmd npm
require_cmd java
require_cmd mvn
require_cmd python3

NODE_VER="$(node -v | sed 's/^v//')"
NPM_VER="$(npm -v)"
JAVA_VER="$(java -version 2>&1 | head -n1 | sed -E 's/.*version "([0-9]+).*/\1/')"
MVN_VER="$(mvn -v 2>/dev/null | awk '/Apache Maven/ {print $3; exit}')"
PY_VER="$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')"

echo "[env-check] node=$NODE_VER npm=$NPM_VER java-major=$JAVA_VER maven=$MVN_VER python=$PY_VER"

ver_ge "$NODE_VER" "20.19.4" || fail "Node.js must be >= 20.19.4 (current: $NODE_VER)"
ver_ge "$NPM_VER" "10.0.0" || fail "npm must be >= 10.0.0 (current: $NPM_VER)"
ver_ge "$MVN_VER" "3.9.0" || fail "Maven must be >= 3.9.0 (current: $MVN_VER)"
ver_ge "$PY_VER" "3.11.0" || fail "Python must be >= 3.11.0 (current: $PY_VER)"

if [ "$JAVA_VER" != "22" ]; then
  fail "Java major version must be 22 for Android builds (current major: $JAVA_VER)"
fi

if [ ! -f ".nvmrc" ]; then
  fail ".nvmrc missing at repo root"
fi

echo "[env-check] OK"
