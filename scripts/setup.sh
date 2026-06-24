#!/bin/bash
# =============================================
# Setup-Skript: Raspberry Pi LoRa Temperatur-Projekt
# =============================================
# Failsafe-Eigenschaften:
#   - Kann gefahrlos mehrfach ausgeführt werden (idempotent)
#   - Bricht bei Fehlern sofort ab (set -e)
#   - Findet den richtigen /boot-Pfad automatisch (Bookworm vs. älter)
#   - Überschreibt eine vorhandene .env NICHT
# =============================================

set -euo pipefail

echo "========================================"
echo "  LoRa Temperatur-Sensor Setup"
echo "========================================"

# Immer aus dem Projektordner heraus arbeiten (egal von wo aufgerufen)
PROJECT_DIR="$(cd "$(dirname "$(dirname "${BASH_SOURCE[0]}")")" && pwd)"
cd "$PROJECT_DIR"
echo "Projektordner: $PROJECT_DIR"

# Richtigen Pfad zur Boot-Konfiguration finden.
# Raspberry Pi OS Bookworm (2023+): /boot/firmware/config.txt
# Ältere Versionen:                 /boot/config.txt
if [ -f /boot/firmware/config.txt ]; then
    BOOT_CONFIG="/boot/firmware/config.txt"
elif [ -f /boot/config.txt ]; then
    BOOT_CONFIG="/boot/config.txt"
else
    BOOT_CONFIG=""
    echo "  ⚠ Keine config.txt gefunden – läuft dieses Skript wirklich auf einem Raspberry Pi?"
    echo "    UART/I2C werden übersprungen. Setup wird trotzdem fortgesetzt."
fi

REBOOT_NEEDED=0

# 1. System-Pakete aktualisieren
echo ""
echo "[1/6] System aktualisieren..."
sudo apt-get update -q
sudo apt-get install -y python3-venv python3-pip

# 2. Serielle Schnittstelle aktivieren (falls noch nicht geschehen)
echo ""
echo "[2/6] Serielle Schnittstelle prüfen..."
if [ -n "$BOOT_CONFIG" ]; then
    if ! grep -q "^enable_uart=1" "$BOOT_CONFIG"; then
        echo "Aktiviere UART in $BOOT_CONFIG..."
        echo "enable_uart=1" | sudo tee -a "$BOOT_CONFIG" >/dev/null
        REBOOT_NEEDED=1
    else
        echo "  ✓ UART bereits aktiviert."
    fi
fi

# 3. I2C aktivieren (für BME280)
echo ""
echo "[3/6] I2C prüfen..."
if [ -n "$BOOT_CONFIG" ]; then
    if ! grep -q "^dtparam=i2c_arm=on" "$BOOT_CONFIG"; then
        echo "Aktiviere I2C in $BOOT_CONFIG..."
        echo "dtparam=i2c_arm=on" | sudo tee -a "$BOOT_CONFIG" >/dev/null
        REBOOT_NEEDED=1
    else
        echo "  ✓ I2C bereits aktiviert."
    fi
fi
sudo apt-get install -y i2c-tools

# 4. Virtual Environment erstellen (nur falls noch nicht vorhanden)
echo ""
echo "[4/6] Python Virtual Environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "  ✓ venv/ erstellt."
else
    echo "  ✓ venv/ bereits vorhanden – wird wiederverwendet."
fi
# shellcheck disable=SC1091
source venv/bin/activate

# 5. Python-Pakete installieren
echo ""
echo "[5/6] Python-Pakete installieren..."
pip install --upgrade pip -q
pip install -r requirements.txt

# 6. .env-Datei anlegen (vorhandene wird NICHT überschrieben)
echo ""
echo "[6/6] Konfigurationsdatei prüfen..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "  ✓ .env wurde aus .env.example erstellt."
    echo "  ➜ Bitte .env anpassen (z.B. SENDER_NAME setzen)!"
else
    echo "  ✓ .env bereits vorhanden – bleibt unverändert."
fi

echo ""
echo "========================================"
echo "  Setup abgeschlossen!"
echo "========================================"
echo ""
echo "Nächste Schritte:"
echo "  1. .env öffnen und SENDER_NAME anpassen:  nano .env"
echo "  2. Virtual Environment aktivieren:        source venv/bin/activate"
echo "  3. Sender starten:                        python sender.py"
echo "  4. Empfänger starten:                     python receiver.py"
echo ""
if [ "$REBOOT_NEEDED" -eq 1 ]; then
    echo "  ⚠ UART/I2C wurde neu aktiviert – ein Neustart ist nötig: sudo reboot"
    echo ""
fi
