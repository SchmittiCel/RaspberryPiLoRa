#!/bin/bash
# =============================================
# Setup-Skript: Raspberry Pi LoRa Temperatur-Projekt
# =============================================

set -e  # Bei Fehler abbrechen

echo "========================================"
echo "  LoRa Temperatur-Sensor Setup"
echo "========================================"

# 1. System-Pakete aktualisieren
echo ""
echo "[1/6] System aktualisieren..."
sudo apt-get update -q
sudo apt-get install -y python3-venv python3-pip

# 2. Serielle Schnittstelle aktivieren (falls noch nicht geschehen)
echo ""
echo "[2/6] Serielle Schnittstelle prüfen..."
if ! grep -q "enable_uart=1" /boot/config.txt; then
    echo "Aktiviere UART in /boot/config.txt..."
    echo "enable_uart=1" | sudo tee -a /boot/config.txt
    echo "  ⚠ Neustart erforderlich nach dem Setup!"
fi

# 3. I2C aktivieren (für BME280)
echo ""
echo "[3/6] I2C prüfen..."
if ! grep -q "dtparam=i2c_arm=on" /boot/config.txt; then
    echo "Aktiviere I2C in /boot/config.txt..."
    echo "dtparam=i2c_arm=on" | sudo tee -a /boot/config.txt
fi
sudo apt-get install -y i2c-tools

# 4. Virtual Environment erstellen
echo ""
echo "[4/6] Python Virtual Environment erstellen..."
python3 -m venv venv
source venv/bin/activate

# 5. Python-Pakete installieren
echo ""
echo "[5/6] Python-Pakete installieren..."
pip install --upgrade pip -q
pip install -r requirements.txt

# 6. .env-Datei anlegen (falls nicht vorhanden)
echo ""
echo "[6/6] Konfigurationsdatei prüfen..."
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "  ✓ .env wurde aus .env.example erstellt."
    echo "  ➜ Bitte .env anpassen (z.B. SENDER_NAME setzen)!"
else
    echo "  ✓ .env bereits vorhanden."
fi

echo ""
echo "========================================"
echo "  Setup abgeschlossen!"
echo "========================================"
echo ""
echo "Nächste Schritte:"
echo "  1. .env öffnen und SENDER_NAME anpassen"
echo "  2. Virtual Environment aktivieren:  source venv/bin/activate"
echo "  3. Sender starten:                  python sender.py"
echo "  4. Empfänger starten:               python receiver.py"
echo ""
echo "  ⚠ Falls UART/I2C neu aktiviert wurde: sudo reboot"
echo ""
