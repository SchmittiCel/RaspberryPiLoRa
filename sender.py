"""
sender.py – LoRa Temperatursender mit ECDH-Schlüsselaustausch
==============================================================
Bedienung:
  - Programm starten → wartet auf Tastendruck oder eingehenden Handshake
  - [H] drücken → ECDH-Handshake starten (eigenen Public Key senden)
  - Nach erfolgreichem Handshake: automatisches Senden der Temperatur
  - [H] erneut drücken → neuen Handshake starten (neuer Session-Key)
"""

import time
import os
import sys
import select
import serial
from smbus2 import SMBus
import bme280
from dotenv import load_dotenv
import crypto  # crypto.py im selben Ordner

# -------- KONFIGURATION (.env) --------
load_dotenv()

SENDER_NAME   = os.getenv("SENDER_NAME", "Unbekannt")
SERIAL_PORT   = os.getenv("SERIAL_PORT", "/dev/serial0")
BAUD_RATE     = int(os.getenv("BAUD_RATE", 9600))
I2C_PORT      = int(os.getenv("I2C_PORT", 1))
I2C_ADDRESS   = int(os.getenv("I2C_ADDRESS", "0x76"), 16)
SEND_INTERVAL = int(os.getenv("SEND_INTERVAL", 2))

# Protokoll-Präfixe für LoRa-Nachrichten
PREFIX_HELLO = "HELLO:"   # Public Key senden
PREFIX_ACK   = "ACK:"     # Public Key der Gegenseite (Antwort)
PREFIX_DATA  = "DATA:"    # Verschlüsselte Nutzdaten

# -------- BME280 SETUP --------
bus = SMBus(I2C_PORT)
calibration = bme280.load_calibration_params(bus, I2C_ADDRESS)

def read_temp() -> float:
    data = bme280.sample(bus, I2C_ADDRESS, calibration)
    return data.temperature

# -------- LORA SETUP --------
lora = serial.Serial(SERIAL_PORT, baudrate=BAUD_RATE, timeout=0.1)

# ⚠ ACHTUNG (zu prüfen mit echter Hardware):
# receiver.py schaltet das Wio-E5-Modul per AT-Befehl in den LoRa-Empfangsmodus
# (AT+MODE=TEST / AT+TEST=RXLRPKT). Damit der Empfänger etwas hört, muss der
# Sender ebenfalls über das Modul SENDEN – beim Wio-E5 im TEST-Modus z.B. mit:
#     AT+MODE=TEST
#     AT+TEST=TXLRPKT,"<payload-als-hex>"
# Aktuell schreibt lora_send() nur Rohdaten auf die serielle Leitung. Das
# funktioniert nur, wenn das Modul im transparenten Modus läuft – NICHT im
# TEST-Modus, den der Empfänger einstellt. Sender und Empfänger müssen
# denselben Modus verwenden, sonst kommt nichts an.

def lora_send(msg: str):
    lora.write((msg + "\r\n").encode())

def lora_readline() -> str | None:
    line = lora.readline().decode(errors="replace").strip()
    return line if line else None

# -------- TASTATUR (non-blocking) --------
def key_pressed() -> str | None:
    """Gibt gedrückte Taste zurück (ohne Enter), oder None."""
    if select.select([sys.stdin], [], [], 0)[0]:
        return sys.stdin.read(1).upper()
    return None

# -------- HANDSHAKE --------
private_key, public_key = crypto.generate_keypair()
cipher = None  # Wird nach erfolgreichem Handshake gesetzt

def start_handshake():
    """Sendet eigenen Public Key → initiiert den Handshake."""
    global private_key, public_key, cipher
    private_key, public_key = crypto.generate_keypair()  # frischer Key
    cipher = None
    pub_hex = crypto.serialize_public_key(public_key)
    lora_send(PREFIX_HELLO + pub_hex)
    print(f"\n[HANDSHAKE] Public Key gesendet: {pub_hex[:16]}...")
    print("  Warte auf ACK vom Empfänger...")

def handle_incoming(line: str):
    """Verarbeitet empfangene LoRa-Nachrichten."""
    global cipher

    if line.startswith(PREFIX_HELLO):
        # Gegenseite hat Handshake gestartet → mit eigenem Key antworten
        peer_hex = line[len(PREFIX_HELLO):]
        peer_pub = crypto.deserialize_public_key(peer_hex)
        cipher = crypto.derive_shared_key(private_key, peer_pub)
        # ACK mit eigenem Public Key zurücksenden
        pub_hex = crypto.serialize_public_key(public_key)
        lora_send(PREFIX_ACK + pub_hex)
        print(f"\n[HANDSHAKE] HELLO empfangen → ACK gesendet. Session-Key aktiv ✓")

    elif line.startswith(PREFIX_ACK):
        # Empfänger hat geantwortet → Key ableiten
        peer_hex = line[len(PREFIX_ACK):]
        peer_pub = crypto.deserialize_public_key(peer_hex)
        cipher = crypto.derive_shared_key(private_key, peer_pub)
        print(f"[HANDSHAKE] ACK empfangen. Session-Key aktiv ✓\n")

    elif line.startswith(PREFIX_DATA):
        # Verschlüsselte Nachricht vom Empfänger (optional, falls bidirektional)
        if cipher is None:
            print("[WARN] Daten empfangen, aber kein Session-Key – Handshake nötig!")
            return
        token = line[len(PREFIX_DATA):]
        plaintext = crypto.decrypt(cipher, token)
        print(f"[EMPFANGEN] {plaintext if plaintext else '⚠ Entschlüsselung fehlgeschlagen'}")

# -------- HAUPTSCHLEIFE --------
print(f"Sender gestartet | Name: {SENDER_NAME} | Port: {SERIAL_PORT}")
print("Tasten: [H] Handshake starten\n")

last_send = 0.0

while True:
    # Tastatur prüfen
    key = key_pressed()
    if key == "H":
        start_handshake()

    # Eingehende LoRa-Nachrichten prüfen
    incoming = lora_readline()
    if incoming:
        handle_incoming(incoming)

    # Temperatur senden (nur wenn Session-Key vorhanden)
    if cipher and (time.time() - last_send >= SEND_INTERVAL):
        temp = read_temp()
        plaintext = f"TEMP:{temp:.2f}C|{SENDER_NAME}"
        encrypted = crypto.encrypt(cipher, plaintext)
        lora_send(PREFIX_DATA + encrypted)
        print(f"[SEND] {plaintext}")
        last_send = time.time()

    time.sleep(0.05)
