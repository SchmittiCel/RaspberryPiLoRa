#!/bin/bash
# =============================================
# killswitch.sh – Projekt vollständig entfernen
# & Raspberry Pi auf Ausgangszustand zurücksetzen
# =============================================
# Folgendes wird rückgängig gemacht:
#   - Projektordner gelöscht
#   - UART (enable_uart=1) aus der Boot-Konfiguration entfernt
#   - I2C  (dtparam=i2c_arm=on) aus der Boot-Konfiguration entfernt
#   - i2c-tools deinstalliert
#   - Neustart optional
# =============================================

set -e

RED='\033[0;31m'
YELLOW='\033[1;33m'
GREEN='\033[0;32m'
NC='\033[0m'

echo ""
echo -e "${RED}╔══════════════════════════════════════════╗${NC}"
echo -e "${RED}║        ⚠  KILLSWITCH  ⚠                 ║${NC}"
echo -e "${RED}║  Dieses Skript löscht das Projekt        ║${NC}"
echo -e "${RED}║  und setzt den Pi zurück.                ║${NC}"
echo -e "${RED}╚══════════════════════════════════════════╝${NC}"
echo ""
SCRIPT_DIR="$(cd "$(dirname "$(dirname "${BASH_SOURCE[0]}")")" && pwd)"

# Richtigen Pfad zur Boot-Konfiguration finden (Bookworm vs. älter)
if [ -f /boot/firmware/config.txt ]; then
    BOOT_CONFIG="/boot/firmware/config.txt"
else
    BOOT_CONFIG="/boot/config.txt"
fi

echo -e "${YELLOW}Projektordner:${NC} $SCRIPT_DIR"
echo ""
echo "Folgendes wird durchgeführt:"
echo "  [1] Projektordner löschen:        $SCRIPT_DIR"
echo "  [2] UART deaktivieren:            enable_uart=1 aus $BOOT_CONFIG"
echo "  [3] I2C deaktivieren:             dtparam=i2c_arm=on aus $BOOT_CONFIG"
echo "  [4] i2c-tools deinstallieren"
echo "  [5] Neustart (optional, empfohlen)"
echo ""
read -rp "Sicher fortfahren? [j/N] " CONFIRM
if [[ "$CONFIRM" != "j" && "$CONFIRM" != "J" ]]; then
    echo "Abgebrochen."
    exit 0
fi

# ---- [1] Projektordner löschen ----
echo ""
echo "[1/4] Projektordner löschen..."
cd "$HOME"
if [ -d "$SCRIPT_DIR" ]; then
    rm -rf "$SCRIPT_DIR"
    echo -e "  ${GREEN}✓${NC} $SCRIPT_DIR gelöscht."
else
    echo "  Ordner nicht gefunden, übersprungen."
fi

# ---- [2] UART aus der Boot-Konfiguration entfernen ----
echo ""
echo "[2/4] UART deaktivieren..."
if grep -q "enable_uart=1" "$BOOT_CONFIG"; then
    sudo sed -i '/enable_uart=1/d' "$BOOT_CONFIG"
    echo -e "  ${GREEN}✓${NC} enable_uart=1 entfernt."
else
    echo "  UART-Eintrag nicht vorhanden, übersprungen."
fi

# ---- [3] I2C aus der Boot-Konfiguration entfernen ----
echo ""
echo "[3/4] I2C deaktivieren..."
if grep -q "dtparam=i2c_arm=on" "$BOOT_CONFIG"; then
    sudo sed -i '/dtparam=i2c_arm=on/d' "$BOOT_CONFIG"
    echo -e "  ${GREEN}✓${NC} dtparam=i2c_arm=on entfernt."
else
    echo "  I2C-Eintrag nicht vorhanden, übersprungen."
fi

# ---- [4] i2c-tools deinstallieren ----
echo ""
echo "[4/4] i2c-tools deinstallieren..."
if dpkg -l i2c-tools &>/dev/null; then
    sudo apt-get remove -y i2c-tools -q
    sudo apt-get autoremove -y -q
    echo -e "  ${GREEN}✓${NC} i2c-tools entfernt."
else
    echo "  i2c-tools nicht installiert, übersprungen."
fi

echo ""
echo -e "${GREEN}════════════════════════════════════════${NC}"
echo -e "${GREEN}  Killswitch abgeschlossen.${NC}"
echo -e "${GREEN}════════════════════════════════════════${NC}"
echo ""
echo "  UART und I2C sind deaktiviert."
echo "  Ein Neustart ist empfohlen."
echo ""
read -rp "Jetzt neu starten? [j/N] " REBOOT
if [[ "$REBOOT" == "j" || "$REBOOT" == "J" ]]; then
    echo "Starte neu..."
    sudo reboot
else
    echo "Kein Neustart. Bitte manuell neu starten: sudo reboot"
fi
