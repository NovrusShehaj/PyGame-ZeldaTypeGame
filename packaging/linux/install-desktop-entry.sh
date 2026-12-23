#!/bin/sh
# Add The Hollow Shrine to the desktop's applications menu (P6-02).
# Run once from the extracted "hollow-shrine" folder. Re-run after moving the folder.
# Remove with:  rm ~/.local/share/applications/hollow-shrine.desktop
set -eu

here=$(cd "$(dirname "$0")" && pwd)
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
mkdir -p "$apps"

cat > "$apps/hollow-shrine.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=The Hollow Shrine
Comment=A top-down action-adventure
Exec="$here/hollow-shrine"
Path=$here
Icon=$here/hollow-shrine.png
Terminal=false
Categories=Game;AdventureGame;
EOF

chmod 644 "$apps/hollow-shrine.desktop"
echo "Added $apps/hollow-shrine.desktop"
