#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> Beatport Cart Extractor – Installation"

# Python suchen: bevorzuge brew python3, fallback auf system python3
find_python() {
    for candidate in \
        "$(brew --prefix 2>/dev/null)/bin/python3" \
        /opt/homebrew/bin/python3 \
        /usr/local/bin/python3 \
        /usr/bin/python3; do
        if [[ -x "$candidate" ]]; then
            echo "$candidate"
            return
        fi
    done
    echo ""
}

# Homebrew installieren falls nicht vorhanden
if ! command -v brew &>/dev/null; then
    echo "==> Homebrew nicht gefunden, wird installiert..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    if [[ -f /opt/homebrew/bin/brew ]]; then
        eval "$(/opt/homebrew/bin/brew shellenv)"
    fi
fi

# Python 3 sicherstellen (mindestens 3.9)
PYTHON=$(find_python)
if [[ -z "$PYTHON" ]]; then
    echo "Fehler: Kein Python 3 gefunden."
    if brew install python3 2>/dev/null; then
        PYTHON=$(find_python)
    else
        echo "Bitte Python 3 manuell installieren: https://www.python.org/downloads/"
        exit 1
    fi
fi

PY_VERSION=$("$PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "==> Python $PY_VERSION gefunden: $PYTHON"

# Virtuelles Environment
VENV="$SCRIPT_DIR/venv"
if [[ ! -d "$VENV" ]]; then
    echo "==> Erstelle virtuelles Python-Environment..."
    "$PYTHON" -m venv "$VENV"
else
    echo "==> Virtuelles Environment bereits vorhanden"
fi

PIP="$VENV/bin/pip"

echo "==> Installiere Python-Abhängigkeiten..."
"$PIP" install --upgrade pip --quiet
"$PIP" install -r "$SCRIPT_DIR/requirements.txt"

echo "==> Installiere Playwright Chromium-Browser..."
export PLAYWRIGHT_BROWSERS_PATH="$SCRIPT_DIR/.browsers"
"$VENV/bin/playwright" install chromium

# .env anlegen falls nicht vorhanden
if [[ ! -f "$SCRIPT_DIR/.env" ]]; then
    cp "$SCRIPT_DIR/.env.example" "$SCRIPT_DIR/.env"
    echo ""
    echo "==> .env wurde angelegt. Bitte trage deine Zugangsdaten ein:"
    echo "    $SCRIPT_DIR/.env"
else
    echo "==> .env bereits vorhanden"
fi

echo ""
echo "==> Installation abgeschlossen."
echo "    Starten mit: ./run.sh"
