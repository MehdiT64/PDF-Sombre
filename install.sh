#!/usr/bin/env bash
# Installs "PDF sombre" for the current user (no sudo needed).
#   - command line:  pdf-dark fichier.pdf
#   - app:           "PDF sombre" in the applications menu (drag & drop)
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHARE="$HOME/.local/share/pdf-dark"
BIN="$HOME/.local/bin"
APPS="$HOME/.local/share/applications"
ICONS="$HOME/.local/share/icons/hicolor/scalable/apps"

say()  { printf '\033[1;34m==>\033[0m %s\n' "$*"; }
fail() { printf '\033[1;31mErreur:\033[0m %s\n' "$*" >&2; exit 1; }

command -v python3 >/dev/null || fail "python3 est introuvable."

# --- converter environment (pikepdf, numpy, pillow) in its own venv
mkdir -p "$SHARE" "$BIN" "$APPS" "$ICONS"
if ! "$SHARE/venv/bin/python" -c "import pikepdf, numpy, PIL" 2>/dev/null; then
    say "Création de l'environnement Python (pikepdf, numpy, pillow)..."
    rm -rf -- "$SHARE/venv"
    python3 -m venv "$SHARE/venv" 2>/dev/null || fail "impossible de créer un venv.
  Ubuntu/Debian : sudo apt install python3-venv
  puis relance ./install.sh"
    "$SHARE/venv/bin/python" -m pip install -q --upgrade pip
    "$SHARE/venv/bin/python" -m pip install -q pikepdf numpy pillow
fi

# --- files
say "Installation des fichiers..."
install -m 644 "$SRC/pdf_dark.py" "$SRC/pdf_dark_app.py" "$SHARE/"
install -m 644 "$SRC/io.local.PdfDark.svg" "$ICONS/"

cat > "$BIN/pdf-dark" <<EOF
#!/usr/bin/env bash
exec "$SHARE/venv/bin/python" -I "$SHARE/pdf_dark.py" "\$@"
EOF
cat > "$BIN/pdf-dark-app" <<EOF
#!/usr/bin/env bash
exec /usr/bin/python3 -I "$SHARE/pdf_dark_app.py" "\$@"
EOF
chmod 755 "$BIN/pdf-dark" "$BIN/pdf-dark-app"

cat > "$APPS/io.local.PdfDark.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=PDF sombre
Comment=Crée une version sombre d'un PDF (glisser-déposer)
Exec=$BIN/pdf-dark-app %F
Icon=io.local.PdfDark
Terminal=false
Categories=Utility;
MimeType=application/pdf;
StartupWMClass=io.local.PdfDark
EOF

command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" || true
command -v gtk-update-icon-cache >/dev/null && \
    gtk-update-icon-cache -q -f -t "$HOME/.local/share/icons/hicolor" || true

# --- check the GUI side (uses the system python for GTK)
if ! /usr/bin/python3 -c "import gi; gi.require_version('Gtk','4.0'); gi.require_version('Adw','1')" 2>/dev/null; then
    say "La commande pdf-dark marche, mais l'app a besoin de GTK4 + libadwaita :"
    echo "  Ubuntu/Debian : sudo apt install python3-gi gir1.2-gtk-4.0 gir1.2-adw-1"
    echo "  Fedora        : sudo dnf install python3-gobject gtk4 libadwaita"
fi

case ":$PATH:" in
    *":$BIN:"*) ;;
    *) say "Ajoute $BIN à ton PATH pour utiliser la commande pdf-dark." ;;
esac

say "Terminé. Cherche « PDF sombre » dans tes applications, ou : pdf-dark fichier.pdf"
