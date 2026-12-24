#!/bin/bash
# snakes — run this file: double-click it in Finder, or type its path in Terminal.
cd "$(dirname "$0")" || exit 1
for py in "$HOME"/.os3/python/*/venv/bin/python3 /usr/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if [ -x "$py" ] && "$py" -c 'import tkinter' 2>/dev/null; then
    exec "$py" snake.py "$@"
  fi
done
echo "snakes needs python 3 with tkinter, and none was found on this Mac."
exit 1
