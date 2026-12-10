#!/usr/bin/env bash
# Render each runbook in source/ to a PDF next to this script, on macOS or Linux.
#
# pandoc: PANDOC, else the one on PATH, else pandoc's own release from the pinned
# pypandoc-binary wheel, through uv (nothing to install).
# The browser that prints the PDFs: CHROME, else Google Chrome on a Mac, else chromium or
# google-chrome on PATH, else the newest Chromium that Playwright downloaded.
set -euo pipefail
cd "$(dirname "$0")"

pandoc_path() {
  if [[ -n "${PANDOC:-}" ]]; then
    printf '%s\n' "$PANDOC"
  elif command -v pandoc >/dev/null; then
    command -v pandoc
  else
    uv run --quiet --no-project --with 'pypandoc-binary==1.15' \
      python -c 'import pypandoc; print(pypandoc.get_pandoc_path())'
  fi
}

chrome_path() {
  local mac="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" name found
  if [[ -n "${CHROME:-}" ]]; then
    printf '%s\n' "$CHROME"
    return
  fi
  if [[ -x "$mac" ]]; then
    printf '%s\n' "$mac"
    return
  fi
  for name in chromium chromium-browser google-chrome google-chrome-stable; do
    if command -v "$name" >/dev/null; then
      command -v "$name"
      return
    fi
  done
  found="$(ls -d "$HOME"/.cache/ms-playwright/chromium-*/chrome-linux*/chrome \
    "$HOME"/Library/Caches/ms-playwright/chromium-*/chrome-mac*/*.app/Contents/MacOS/Chromium 2>/dev/null |
    sort -V | tail -n 1 || true)"
  if [[ -n "$found" ]]; then
    printf '%s\n' "$found"
    return
  fi
  echo "build.sh: no Chrome or Chromium found: set CHROME to one" >&2
  return 1
}

pandoc="$(pandoc_path)"
chrome="$(chrome_path)"
html="$(mktemp -d)"
trap 'rm -rf "$html"' EXIT
for source in source/*.md; do
  name="$(basename "$source" .md)"
  "$pandoc" "$source" -s --embed-resources --css runbook.css -o "$html/$name.html"
  rm -f "$name.pdf"
  "$chrome" --headless=new --disable-gpu --no-pdf-header-footer \
    --print-to-pdf="$PWD/$name.pdf" "file://$html/$name.html" 2>&1 | grep -o 'bytes written.*' || true
  [[ -s "$name.pdf" ]] || {
    echo "build.sh: $name.pdf wasn't written" >&2
    exit 1
  }
done
