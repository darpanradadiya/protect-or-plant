#!/bin/bash
# Protect or Plant: start the dashboard on a Mac. Double-click this file.
# If macOS blocks it, right-click the file, choose Open, then Open again.
#
# The first run needs internet: it sets up the Python packages in .venv_app (a few minutes).
# After that the dashboard also runs offline. Without internet the map turns plain (no streets).
#
# Works in the project folder and in the sponsor package (where the project sits in ./code).
# Set POP_NO_BROWSER=1 to start without opening a browser, and POP_PORT to use another port.

cd "$(dirname "$0")" || exit 1
if [ -f code/app/app.py ]; then cd code || exit 1; fi

fail() {
  echo
  echo "$1"
  read -r -p "Press Return to close."
  exit 1
}

[ -f app/app.py ] || fail "Cannot find app/app.py next to this file."

PY=""
for c in python3.12 python3.13 python3.11 python3; do
  if command -v "$c" >/dev/null 2>&1 &&
     "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)' 2>/dev/null; then
    PY="$c"
    break
  fi
done
[ -n "$PY" ] || fail "Python 3.11 or newer is needed. Get it from https://www.python.org/downloads/ and run this file again."

VENV=.venv_app
if [ ! -f "$VENV/installed.txt" ]; then
  echo "First run: setting up the dashboard in $VENV. This needs internet and takes a few minutes."
  "$PY" -m venv "$VENV" || fail "Could not create $VENV."
  "$VENV/bin/python" -m pip install --disable-pip-version-check -r app/requirements.txt ||
    fail "Setup failed. Check the internet connection and run this file again."
  echo "ok" > "$VENV/installed.txt"
fi

PORT="${POP_PORT:-8501}"
URL="http://localhost:$PORT"
echo
echo "Starting the dashboard at $URL"
echo "Close this window or press Control-C to stop it."
if [ -z "$POP_NO_BROWSER" ]; then
  # Open the browser once the app answers its health check (at most 60 seconds).
  (for _ in $(seq 60); do
     if curl -fs "$URL/_stcore/health" >/dev/null 2>&1; then open "$URL"; break; fi
     sleep 1
   done) &
fi
exec "$VENV/bin/python" -m streamlit run app/app.py --server.port "$PORT"
