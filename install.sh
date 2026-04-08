#!/usr/bin/env bash
# ============================================================
#  Howdy Manager – Installer for Ubuntu 25.10
# ============================================================
set -e

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'

info()    { echo -e "${CYAN}▸${NC} $*"; }
success() { echo -e "${GREEN}✓${NC} $*"; }
warn()    { echo -e "${YELLOW}⚠${NC} $*"; }
die()     { echo -e "${RED}✗ $*${NC}"; exit 1; }

echo -e "\n${BOLD}Howdy Manager – Installer${NC}\n"

# ── Check not root ────────────────────────────────────────────────────────
[[ $EUID -eq 0 ]] && die "Don't run this script as root. It will call sudo when needed."

# ── Dependencies ──────────────────────────────────────────────────────────
info "Installing dependencies…"
sudo apt-get update -qq
sudo apt-get install -y -qq \
    python3 \
    python3-gi \
    python3-gi-cairo \
    gir1.2-gtk-4.0 \
    gir1.2-adw-1 \
    libgtk-4-dev \
    libadwaita-1-dev \
    policykit-1 \
    v4l-utils
success "Dependencies installed."

# ── Install app ───────────────────────────────────────────────────────────
info "Installing Howdy Manager…"
sudo install -Dm755 howdy-manager.py /usr/local/bin/howdy-manager
success "App installed to /usr/local/bin/howdy-manager"

# ── Icon ──────────────────────────────────────────────────────────────────
info "Installing icon…"
sudo install -Dm644 icons/howdy-manager.svg \
    /usr/share/icons/hicolor/scalable/apps/howdy-manager.svg
# Also install to pixmaps fallback
sudo install -Dm644 icons/howdy-manager.svg \
    /usr/share/pixmaps/howdy-manager.svg
sudo gtk-update-icon-cache /usr/share/icons/hicolor/ -q --force 2>/dev/null || true
success "Icon installed."

# ── Desktop entry ─────────────────────────────────────────────────────────
info "Installing desktop entry…"
sudo install -Dm644 howdy-manager.desktop \
    /usr/share/applications/howdy-manager.desktop
sudo update-desktop-database /usr/share/applications/ 2>/dev/null || true
success "Desktop entry installed."

# ── Polkit policy (optional) ──────────────────────────────────────────────
info "Installing polkit policy…"
sudo tee /usr/share/polkit-1/actions/io.github.howdy.manager.policy > /dev/null <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE policyconfig PUBLIC
  "-//freedesktop//DTD PolicyKit Policy Configuration 1.0//EN"
  "http://www.freedesktop.org/standards/PolicyKit/1/policyconfig.dtd">
<policyconfig>
  <action id="io.github.howdy.manager.pkexec">
    <description>Manage Howdy face authentication</description>
    <message>Authentication is required to manage Howdy settings</message>
    <defaults>
      <allow_any>auth_admin</allow_any>
      <allow_inactive>auth_admin</allow_inactive>
      <allow_active>auth_admin_keep</allow_active>
    </defaults>
  </action>
</policyconfig>
EOF
success "Polkit policy installed."

echo ""
echo -e "${GREEN}${BOLD}Installation complete!${NC}"
echo -e "  Launch from your app drawer: ${BOLD}Howdy Manager${NC}"
echo -e "  Or run from terminal:        ${BOLD}howdy-manager${NC}"
echo ""
warn "Howdy itself must be installed separately:"
echo -e "  sudo add-apt-repository ppa:boltgolt/howdy"
echo -e "  sudo apt install howdy"
echo ""
