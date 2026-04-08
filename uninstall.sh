#!/usr/bin/env bash
# Howdy Manager – Uninstaller
set -e
echo "Removing Howdy Manager…"
sudo rm -f /usr/local/bin/howdy-manager
sudo rm -f /usr/share/applications/howdy-manager.desktop
sudo rm -f /usr/share/icons/hicolor/scalable/apps/howdy-manager.svg
sudo rm -f /usr/share/pixmaps/howdy-manager.svg
sudo rm -f /usr/share/polkit-1/actions/io.github.howdy.manager.policy
sudo update-desktop-database /usr/share/applications/ 2>/dev/null || true
sudo gtk-update-icon-cache /usr/share/icons/hicolor/ -q --force 2>/dev/null || true
echo "Howdy Manager removed."
