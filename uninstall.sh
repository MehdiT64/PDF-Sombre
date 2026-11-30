#!/usr/bin/env bash
# Removes "PDF sombre". Your PDFs (originals and *_dark.pdf) are not touched.
set -euo pipefail
rm -f -- "$HOME/.local/bin/pdf-dark" \
         "$HOME/.local/bin/pdf-dark-app" \
         "$HOME/.local/share/applications/io.local.PdfDark.desktop" \
         "$HOME/.local/share/icons/hicolor/scalable/apps/io.local.PdfDark.svg"
rm -rf -- "$HOME/.local/share/pdf-dark"
command -v update-desktop-database >/dev/null && \
    update-desktop-database "$HOME/.local/share/applications" || true
echo "PDF sombre a été désinstallé."
