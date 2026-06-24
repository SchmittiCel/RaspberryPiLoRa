# LoRa Temperatur-Sensor – Schulprojekt

Raspberry Pi-Projekt zum drahtlosen Übertragen von Temperaturdaten per LoRa.
Der Sender liest Temperaturwerte vom BME280-Sensor, handelt per **Diffie-Hellman**
einen gemeinsamen Schlüssel aus und sendet dann verschlüsselte Pakete.

> ### 🟢 Neu hier? Erst den Raspberry Pi vorbereiten!
> Wer mit einem **frischen, leeren** Raspberry Pi startet, muss diesen zuerst
> einrichten (Betriebssystem aufspielen, SSH aktivieren, erster Start).
> 👉 **Beginne mit [SETUP.md → Abschnitt 0: Raspberry Pi vorbereiten](SETUP.md#0-raspberry-pi-vorbereiten).**
> Danach kommst du hierher zurück und folgst dem Setup weiter unten.

> ### 🔌 Hardware noch nicht verkabelt?
> Wie BME280 und LoRa-Modul angeschlossen werden, steht unter
> [Verkabelung / Hardware-Aufbau](#verkabelung--hardware-aufbau).

---

## Projektstruktur

```
projekt/
├── sender.py            # BME280 lesen & verschlüsselt per LoRa senden
├── receiver.py          # LoRa-Pakete empfangen & entschlüsseln
├── crypto.py            # DH-Schlüsselaustausch + Verschlüsselung (simple/secure)
├── requirements.txt     # Python-Abhängigkeiten
├── .env                 # Konfiguration (NICHT ins Git einchecken!)
├── .env.example         # Vorlage für .env
├── scripts/
│   ├── setup.sh         # Einmaliges Setup-Skript
│   └── killswitch.sh    # Projekt entfernen & Pi zurücksetzen
├── SETUP.md             # Ausführliche Setup-Anleitung (Pi, Ports, Hardware)
└── README.md            # Diese Datei
```

---

## Hardware-Voraussetzungen

| Komponente | Anschluss |
|---|---|
| BME280 Temperatursensor | I2C (SDA/SCL, Adresse 0x76) |
| LoRa-Modul (z.B. Wio-E5) | UART (/dev/serial0) |

---

## Verkabelung / Hardware-Aufbau

> ⚠ **Strom IMMER ausschalten**, bevor du Kabel steckst oder umsteckst.
> BME280 und Wio-E5 laufen mit **3,3 V** – niemals an 5 V anschließen, sonst gehen
> die Module kaputt!

Die Pin-Nummern unten sind die **physischen Pin-Nummern** der 40-poligen
Stiftleiste (so wie sie auf dem Board liegen, von 1 bis 40). Ein Pinout-Bild
findest du jederzeit mit dem Befehl `pinout` auf dem Pi.

### BME280 (Temperatursensor) – über I2C

| BME280-Pin | Raspberry Pi (physischer Pin) | Funktion |
|---|---|---|
| VIN / VCC | Pin 1  (3V3) | Stromversorgung 3,3 V |
| GND | Pin 6  (GND) | Masse |
| SCL | Pin 5  (GPIO 3 / SCL) | I2C-Takt |
| SDA | Pin 3  (GPIO 2 / SDA) | I2C-Daten |

> Adresse standardmäßig `0x76` (SDO auf GND). Liegt SDO auf 3,3 V, wird es `0x77`.

### LoRa-Modul Wio-E5 – über UART

Bei UART werden **TX und RX über Kreuz** verbunden (TX des einen geht an RX des
anderen):

| Wio-E5-Pin | Raspberry Pi (physischer Pin) | Funktion |
|---|---|---|
| 3V3 / VCC | Pin 17 (3V3) | Stromversorgung 3,3 V |
| GND | Pin 9  (GND) | Masse |
| RX | Pin 8  (GPIO 14 / TXD) | Pi **sendet** → Modul empfängt |
| TX | Pin 10 (GPIO 15 / RXD) | Pi **empfängt** ← Modul sendet |

### Schematische Übersicht

```
   Raspberry Pi 40-Pin-Header
   ┌───────────────────────────┐
   │ Pin 1  3V3 ───► BME280 VIN │
   │ Pin 3  SDA ───► BME280 SDA │
   │ Pin 5  SCL ───► BME280 SCL │
   │ Pin 6  GND ───► BME280 GND │
   │                            │
   │ Pin 8  TXD ───► Wio-E5 RX  │   (über Kreuz!)
   │ Pin 9  GND ───► Wio-E5 GND │
   │ Pin 10 RXD ◄─── Wio-E5 TX  │   (über Kreuz!)
   │ Pin 17 3V3 ───► Wio-E5 3V3 │
   └───────────────────────────┘
```

Nach dem Verkabeln prüfen, ob beide Geräte erkannt werden – siehe
[SETUP.md → Ports auslesen](SETUP.md#1-ports-auslesen).

---

## Einmaliges Setup

> Voraussetzung: Der Raspberry Pi ist bereits eingerichtet (siehe
> [SETUP.md → Abschnitt 0](SETUP.md#0-raspberry-pi-vorbereiten)) und die
> Hardware ist verkabelt (siehe [Verkabelung](#verkabelung--hardware-aufbau)).

### 1. Projekt herunterladen / kopieren

```bash
cd ~
git clone <repo-url> lora-projekt   # oder Ordner kopieren
cd lora-projekt
```

### 2. Setup-Skript ausführen

```bash
chmod +x scripts/setup.sh
./scripts/setup.sh
```

Das Skript ist **failsafe**: Es kann gefahrlos mehrfach ausgeführt werden, findet
den richtigen `config.txt`-Pfad automatisch und überschreibt eine vorhandene
`.env` nicht. Es erledigt automatisch:
- System-Updates
- UART & I2C aktivieren (in `config.txt` – Pfad wird automatisch erkannt)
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
| `CRYPTO_MODE` | Verschlüsselungsmodus: `simple` oder `secure` | `simple` |

> Kein fester `ENCRYPTION_KEY` nötig – der Schlüssel wird per Diffie-Hellman
> automatisch ausgehandelt!
>
> **`CRYPTO_MODE` steuert, wie verschlüsselt wird** (siehe unten):
> - `simple` → einfaches DH (p=23, g=5) + Caesar-Verschlüsselung, **Standard für
>   die Schulaufgabe** (gut nachvollziehbar, von Hand nachrechenbar).
> - `secure` → echtes X25519 ECDH + Fernet (AES-128), für den realistischen Einsatz.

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

## Verschlüsselung – Wie funktioniert Diffie-Hellman?

Das Projekt kennt **zwei Modi**, umschaltbar über `CRYPTO_MODE` in der `.env`:

| Modus | Schlüsselaustausch | Verschlüsselung | Wofür |
|---|---|---|---|
| `simple` (Standard) | DH mit `p=23, g=5` | Caesar-Shift | Schulaufgabe – jeder Rechenschritt ist von Hand nachvollziehbar |
| `secure` | X25519 ECDH | Fernet (AES-128 + HMAC-SHA256) | Realistischer Einsatz |

Beide Modi nutzen **dasselbe Prinzip** (Diffie-Hellman) und dieselbe Schnittstelle
im Code (`crypto.py`) – nur die Mathematik dahinter ist im `secure`-Modus echt
kryptografisch sicher. Die folgende Erklärung gilt für **beide** Modi; der
`secure`-Modus nutzt zusätzlich elliptische Kurven (X25519) und Fernet.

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
