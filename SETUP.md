# Setup-Dokumentation

Diese Datei erklärt das automatische Setup per Skript sowie den vollständigen manuellen Weg Schritt für Schritt. Außerdem beschreibt sie, wie die richtigen Ports (UART & I2C) gefunden und überprüft werden.

---

## Inhaltsverzeichnis

0. [Raspberry Pi vorbereiten](#0-raspberry-pi-vorbereiten)
1. [Ports auslesen](#1-ports-auslesen)
2. [Automatisches Setup](#2-automatisches-setup-setupsh)
3. [Manuelles Setup](#3-manuelles-setup-schritt-für-schritt)
4. [Projekt entfernen (Killswitch)](#4-projekt-entfernen-killswitchsh)

---

## 0. Raspberry Pi vorbereiten

> Diesen Abschnitt nur durchführen, wenn du mit einem **frischen, leeren**
> Raspberry Pi (bzw. einer leeren SD-Karte) startest. Ist der Pi schon
> eingerichtet und du kommst per SSH oder Bildschirm drauf, springe direkt zu
> [Abschnitt 1](#1-ports-auslesen).

### Was du brauchst

- Raspberry Pi (3, 4 oder 5) + Netzteil
- microSD-Karte (mind. 8 GB) + Kartenleser
- Einen zweiten Computer mit Internet

### Schritt 1 – Betriebssystem aufspielen (Raspberry Pi Imager)

1. **Raspberry Pi Imager** herunterladen und installieren:
   <https://www.raspberrypi.com/software/>
2. SD-Karte in den Kartenleser stecken, Imager starten.
3. **„CHOOSE DEVICE"** → dein Pi-Modell wählen.
4. **„CHOOSE OS"** → *Raspberry Pi OS (64-bit)* (oder *Lite*, wenn ohne Desktop).
5. **„CHOOSE STORAGE"** → die SD-Karte auswählen.
6. **Zahnrad / „EDIT SETTINGS"** (wichtig – spart später viel Arbeit!):
   - **Hostname** setzen, z. B. `lora-pi`
   - **Benutzername + Passwort** festlegen (merken!)
   - **WLAN** konfigurieren (SSID + Passwort + Land)
   - Reiter **Services** → **SSH aktivieren** (Passwort-Anmeldung)
7. **„WRITE"** → die Karte wird beschrieben. Danach SD-Karte auswerfen.

### Schritt 2 – Erster Start

1. SD-Karte in den Pi stecken, Netzteil anschließen.
2. Pi 1–2 Minuten booten lassen.
3. Per SSH verbinden (vom anderen Computer aus):
   ```bash
   ssh <benutzername>@lora-pi.local
   # falls .local nicht geht, IP-Adresse aus dem Router verwenden
   ```
   Oder direkt Tastatur + Bildschirm anschließen.

### Schritt 3 – System aktualisieren

```bash
sudo apt-get update
sudo apt-get full-upgrade -y
sudo reboot
```

### Schritt 4 – Git installieren und Projekt holen

```bash
sudo apt-get install -y git
cd ~
git clone <repo-url> lora-projekt
cd lora-projekt
```

> ✅ Ab hier ist der Pi bereit. Verkabele jetzt die Hardware
> (siehe [README → Verkabelung](README.md#verkabelung--hardware-aufbau)) und
> mach mit [Abschnitt 1](#1-ports-auslesen) weiter.

---

## 1. Ports auslesen

Bevor das Projekt gestartet wird, sollte überprüft werden, auf welchem Port das LoRa-Modul und der BME280-Sensor hängen.

### UART-Port (LoRa-Modul)

Das LoRa-Modul kommuniziert über die serielle Schnittstelle (UART).

**Alle seriellen Ports anzeigen:**
```bash
ls /dev/serial*
ls /dev/ttyS* /dev/ttyAMA*
```

Typische Ausgaben auf dem Raspberry Pi:

| Port | Bedeutung |
|---|---|
| `/dev/serial0` | Symbolischer Link auf den primären UART (Standard) |
| `/dev/serial1` | Symbolischer Link auf den sekundären UART |
| `/dev/ttyAMA0` | Hardware-UART (Pi 1/2/3: primär, Pi 4/5: sekundär) |
| `/dev/ttyS0` | Mini-UART (auf Pi 3/4/5 oft der primäre) |

**Prüfen, worauf `serial0` zeigt:**
```bash
ls -la /dev/serial0
```
Beispielausgabe: `/dev/serial0 -> ttyAMA0`

**Überprüfen ob das LoRa-Modul antwortet (AT-Befehl):**
```bash
# Minicom installieren (einmalig)
sudo apt-get install minicom -y

# Verbindung testen (Baudrate 9600, Strg+A dann X zum Beenden)
minicom -D /dev/serial0 -b 9600
```
Tipp ohne minicom – schneller Einzeiler:
```bash
echo -e "AT\r\n" > /dev/serial0 && timeout 1 cat /dev/serial0
```

**In `.env` eintragen:**
```
SERIAL_PORT=/dev/serial0
BAUD_RATE=9600
```

---

### I2C-Port & Adresse (BME280-Sensor)

**I2C-Bus scannen – zeigt alle angeschlossenen Geräte:**
```bash
i2cdetect -y 1
```

Beispielausgabe (BME280 bei Adresse 0x76):
```
     0  1  2  3  4  5  6  7  8  9  a  b  c  d  e  f
00:          -- -- -- -- -- -- -- -- -- -- -- -- --
10: -- -- -- -- -- -- -- -- -- -- -- -- -- -- -- --
...
70: -- -- -- -- -- -- 76 --
```

> Die `1` in `i2cdetect -y 1` steht für Bus 1 (GPIO 2/3). Das ist auf allen aktuellen Raspberry Pis der Standard. Bei älteren Modellen (Pi 1 Rev. 1) ggf. `i2cdetect -y 0` versuchen.

**Mögliche BME280-Adressen:**

| Adresse | Wann |
|---|---|
| `0x76` | SDO-Pin auf GND (Standard/Werkseinstellung) |
| `0x77` | SDO-Pin auf 3.3V |

**In `.env` eintragen:**
```
I2C_PORT=1
I2C_ADDRESS=0x76
```

---

### Zusammenfassung: Port-Checkliste

```bash
# 1. Serielle Ports anzeigen
ls /dev/serial*

# 2. Wohin zeigt serial0?
ls -la /dev/serial0

# 3. I2C-Geräte scannen
i2cdetect -y 1

# 4. UART aktiv?
grep "enable_uart" /boot/firmware/config.txt 2>/dev/null || grep "enable_uart" /boot/config.txt

# 5. I2C aktiv?
grep "i2c" /boot/firmware/config.txt 2>/dev/null || grep "i2c" /boot/config.txt
```

> **Pfad-Hinweis:** Seit Raspberry Pi OS *Bookworm* (2023) liegt die
> Boot-Konfiguration unter `/boot/firmware/config.txt`. Auf älteren Versionen ist
> es `/boot/config.txt`. Das `setup.sh`-Skript erkennt den richtigen Pfad
> automatisch; bei manuellen Befehlen ggf. den passenden Pfad einsetzen.

---

## 2. Automatisches Setup (`setup.sh`)

Das Skript erledigt alle Schritte des manuellen Setups automatisch. Es ist
**failsafe**: mehrfaches Ausführen ist gefahrlos, eine vorhandene `.env` bleibt
erhalten, und der richtige `config.txt`-Pfad wird automatisch erkannt.

```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

**Was das Skript intern macht:**

| Schritt | Befehl |
|---|---|
| System aktualisieren | `sudo apt-get update && apt-get install python3-venv python3-pip` |
| Boot-Pfad finden | `/boot/firmware/config.txt` oder `/boot/config.txt` (automatisch) |
| UART aktivieren | `echo "enable_uart=1" >> <config.txt>` |
| I2C aktivieren | `echo "dtparam=i2c_arm=on" >> <config.txt>` |
| i2c-tools installieren | `sudo apt-get install i2c-tools` |
| venv anlegen | `python3 -m venv venv` |
| Pakete installieren | `pip install -r requirements.txt` |
| .env erstellen | `cp .env.example .env` |

> ⚠ Falls UART oder I2C neu aktiviert wurden, ist ein Neustart erforderlich:
> ```bash
> sudo reboot
> ```

---

## 3. Manuelles Setup (Schritt für Schritt)

Falls das Skript nicht verwendet werden soll oder ein Fehler auftritt, kann jeder Schritt einzeln ausgeführt werden.

### Schritt 1 – System aktualisieren

```bash
sudo apt-get update
sudo apt-get install -y python3-venv python3-pip
```

> Der einfachste und sicherste Weg ist `raspi-config` – es findet den richtigen
> `config.txt`-Pfad selbst. Die direkte Datei-Bearbeitung darunter ist nur ein
> Fallback (Pfad je nach OS-Version: `/boot/firmware/config.txt` ab Bookworm,
> sonst `/boot/config.txt`).

### Schritt 2 – UART aktivieren

**Empfohlen – über das Konfigurationsmenü:**
```bash
sudo raspi-config
# → Interface Options → Serial Port
# → "Would you like a login shell over serial?" → No
# → "Would you like the serial port hardware to be enabled?" → Yes
```

Fallback – direkt in der Datei (passenden Pfad einsetzen):
```bash
CONFIG=$( [ -f /boot/firmware/config.txt ] && echo /boot/firmware/config.txt || echo /boot/config.txt )
grep "enable_uart" "$CONFIG"                          # prüfen ob aktiv
echo "enable_uart=1" | sudo tee -a "$CONFIG"          # falls nicht: hinzufügen
```

### Schritt 3 – I2C aktivieren

**Empfohlen – über raspi-config:**
```bash
sudo raspi-config
# → Interface Options → I2C → Yes
```

Fallback – direkt in der Datei:
```bash
CONFIG=$( [ -f /boot/firmware/config.txt ] && echo /boot/firmware/config.txt || echo /boot/config.txt )
grep "i2c_arm" "$CONFIG"                               # prüfen ob aktiv
echo "dtparam=i2c_arm=on" | sudo tee -a "$CONFIG"      # falls nicht: hinzufügen
```

i2c-tools installieren (für `i2cdetect`):
```bash
sudo apt-get install -y i2c-tools
```

### Schritt 4 – Neu starten

```bash
sudo reboot
```

Nach dem Neustart prüfen:
```bash
# UART verfügbar?
ls /dev/serial0

# I2C verfügbar?
ls /dev/i2c-1

# BME280 erkannt?
i2cdetect -y 1
```

### Schritt 5 – Virtual Environment erstellen

```bash
# Im Projektordner
python3 -m venv venv

# Aktivieren
source venv/bin/activate

# Prüfen: (venv) sollte vor dem Prompt erscheinen
```

> Das venv muss bei jedem neuen Terminal erneut aktiviert werden:
> ```bash
> source venv/bin/activate
> ```

### Schritt 6 – Python-Pakete installieren

```bash
# venv muss aktiv sein!
pip install --upgrade pip
pip install -r requirements.txt

# Installation prüfen
pip list
```

### Schritt 7 – .env erstellen

```bash
cp .env.example .env
nano .env
```

Mindestens anpassen:
- `SENDER_NAME` → eigener Name
- `SERIAL_PORT` → richtiger Port (aus Schritt 1)
- `I2C_ADDRESS` → korrekte Adresse (aus Schritt 1)
- `CRYPTO_MODE` → `simple` für Schulaufgabe, `secure` für echten Betrieb

### Schritt 8 – Starten

```bash
source venv/bin/activate

# Sender
python sender.py

# Empfänger (anderes Terminal oder zweiter Pi)
python receiver.py
```

---

## 4. Projekt entfernen (`killswitch.sh`)

Das Killswitch-Skript entfernt das Projekt vollständig und setzt alle Raspberry-Pi-Einstellungen zurück.

```bash
chmod +x scripts/killswitch.sh
./scripts/killswitch.sh
```

**Was das Skript rückgängig macht:**

| Aktion | Details |
|---|---|
| Projektordner löschen | Kompletter Ordner inkl. venv, .env, alle Dateien |
| UART deaktivieren | `enable_uart=1` wird aus der Boot-Konfiguration entfernt |
| I2C deaktivieren | `dtparam=i2c_arm=on` wird aus der Boot-Konfiguration entfernt |
| i2c-tools entfernen | `apt-get remove i2c-tools` |
| Neustart | Optional, aber empfohlen |

> ⚠ Das Skript fragt zweimal nach Bestätigung: einmal vor dem Löschen, einmal vor dem Neustart. Es gibt kein Zurück nach dem ersten `j`.

**Manuell rückgängig machen** (falls das Skript nicht mehr verfügbar ist):

```bash
# Richtigen Pfad bestimmen (Bookworm vs. älter)
CONFIG=$( [ -f /boot/firmware/config.txt ] && echo /boot/firmware/config.txt || echo /boot/config.txt )

# UART entfernen
sudo sed -i '/enable_uart=1/d' "$CONFIG"

# I2C entfernen
sudo sed -i '/dtparam=i2c_arm=on/d' "$CONFIG"

# i2c-tools deinstallieren
sudo apt-get remove i2c-tools -y

# Projektordner löschen (Pfad anpassen!)
rm -rf ~/lora-projekt

# Neustart
sudo reboot
```
