# LoRa Temperatur-Sensor – Schulprojekt

Raspberry Pi-Projekt zum drahtlosen Übertragen von Temperaturdaten per LoRa.
Der Sender liest Temperaturwerte vom BME280-Sensor, handelt per **ECDH (Diffie-Hellman)**
einen gemeinsamen Schlüssel aus und sendet dann verschlüsselte Pakete.

---

## Projektstruktur

```
projekt/
├── sender.py          # BME280 lesen & verschlüsselt per LoRa senden
├── receiver.py        # LoRa-Pakete empfangen & entschlüsseln
├── crypto.py          # ECDH-Schlüsselaustausch + Fernet-Verschlüsselung
├── requirements.txt   # Python-Abhängigkeiten
├── .env               # Konfiguration (NICHT ins Git einchecken!)
├── .env.example       # Vorlage für .env
├── setup.sh           # Einmaliges Setup-Skript
└── README.md          # Diese Datei
```

---

## Hardware-Voraussetzungen

| Komponente | Anschluss |
|---|---|
| BME280 Temperatursensor | I2C (SDA/SCL, Adresse 0x76) |
| LoRa-Modul (z.B. Wio-E5) | UART (/dev/serial0) |

---

## Einmaliges Setup

### 1. Projekt herunterladen / kopieren

```bash
cd ~
cd lora-projekt
```

### 2. Setup-Skript ausführen

```bash
chmod +x setup.sh
./setup.sh
```

Das Skript erledigt automatisch:
- System-Updates
- UART & I2C aktivieren (in `/boot/config.txt`)
- Python Virtual Environment anlegen (`venv/`)
- Alle Pakete aus `requirements.txt` installieren
- `.env` aus `.env.example` erstellen

> ⚠ **Wichtig:** Falls UART oder I2C neu aktiviert wurde, Neustart erforderlich:
> ```bash
> sudo reboot
> ```

---

## Konfiguration (.env)

```bash
nano .env
```

| Variable | Bedeutung | Beispielwert |
|---|---|---|
| `SENDER_NAME` | Anzeigename im Paket | `Fabi` |
| `SERIAL_PORT` | LoRa UART-Port | `/dev/serial0` |
| `BAUD_RATE` | Baudrate des LoRa-Moduls | `9600` |
| `I2C_PORT` | I2C-Bus-Nummer | `1` |
| `I2C_ADDRESS` | I2C-Adresse des BME280 | `0x76` |
| `SEND_INTERVAL` | Sendeintervall in Sekunden | `2` |

> Kein fester `ENCRYPTION_KEY` mehr nötig – der Schlüssel wird per ECDH automatisch ausgehandelt!

---

## Starten

```bash
source venv/bin/activate
```

**Sender** (Pi mit BME280 + LoRa):
```bash
python sender.py
```

**Empfänger** (Pi mit LoRa):
```bash
python receiver.py
```

---

## Bedienung – Handshake

Der Schlüsselaustausch muss einmal durchgeführt werden, bevor Daten gesendet werden.

```
[Sender]                          [Empfänger]
   │                                   │
   │  [H] drücken                      │
   │──── HELLO:<public_key_hex> ──────►│
   │                                   │  (leitet Session-Key ab)
   │◄─── ACK:<public_key_hex> ─────────│
   │  (leitet Session-Key ab)          │
   │                                   │
   │══ Session-Key aktiv ══════════════│
   │──── DATA:<verschlüsselt> ────────►│  ✓ entschlüsselt
   │──── DATA:<verschlüsselt> ────────►│  ✓ entschlüsselt
```

- **`[H]` auf dem Sender** → initiiert den Handshake
- **`[H]` auf dem Empfänger** → Empfänger kann auch initiieren
- Nach erfolgreichem Handshake sendet der Sender automatisch alle paar Sekunden
- **`[H]` erneut drücken** → neuer Handshake, neuer Session-Key

---

## Verschlüsselung – Wie funktioniert ECDH?

Das Projekt nutzt **X25519 ECDH** (Elliptic Curve Diffie-Hellman) für den Schlüsselaustausch
und **Fernet** (AES-128 + HMAC-SHA256) für die eigentliche Datenverschlüsselung.

### Das Diffie-Hellman-Prinzip (vereinfacht)

Stell dir vor, beide Seiten mischen eine gemeinsame Farbe mit ihrer eigenen Geheimfarbe.
Das Ergebnis schicken sie sich gegenseitig. Jede Seite mischt nochmal ihre Geheimfarbe dazu –
und beide erhalten dieselbe Mischung, ohne je die Geheimfarbe übertragen zu haben.

### Technisch

```
Sender:           privS, pubS = X25519.generate()
Empfänger:        privE, pubE = X25519.generate()

Austausch über LoRa:   pubS ──────► Empfänger
                       pubE ◄────── Empfänger

Sender berechnet:      secret = privS × pubE
Empfänger berechnet:   secret = privE × pubS
                       → beide erhalten denselben secret!

Schlüssel:             fernet_key = SHA256(secret)
```

Der private Schlüssel verlässt das Gerät nie – nur die öffentlichen Keys werden per LoRa übertragen.
Selbst wenn jemand die LoRa-Kommunikation mithört, kann er den Session-Key nicht berechnen.

### Protokoll-Präfixe

| Präfix | Bedeutung |
|---|---|
| `HELLO:<hex>` | Public Key senden, Handshake starten |
| `ACK:<hex>` | Public Key der Gegenseite, Handshake bestätigen |
| `DATA:<token>` | Verschlüsselte Nutzdaten |

---

## Abhängigkeiten

| Paket | Zweck |
|---|---|
| `pyserial` | Kommunikation mit LoRa-Modul über UART |
| `smbus2` | I2C-Kommunikation für BME280 |
| `RPi.bme280` | BME280-Sensor auslesen |
| `python-dotenv` | `.env`-Datei einlesen |
| `cryptography` | X25519 ECDH + Fernet-Verschlüsselung |

---

## Häufige Probleme

| Problem | Lösung |
|---|---|
| `serial.SerialException` | UART aktivieren: `sudo raspi-config` → Interfaces → Serial, dann Neustart |
| `OSError: Remote I/O error` | I2C-Adresse prüfen: `i2cdetect -y 1` |
| `ModuleNotFoundError` | Venv aktiviert? `source venv/bin/activate` |
| Entschlüsselung fehlgeschlagen | Handshake erneut durchführen (`[H]`) |
| Keine LoRa-Pakete | Baudrate in `.env` korrekt? Modul im RX-Modus? |
