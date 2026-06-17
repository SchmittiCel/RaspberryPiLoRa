"""
receiver.py – LoRa Empfänger mit ECDH-Schlüsselaustausch
=========================================================
Bedienung:
  - Programm starten → wartet auf Handshake vom Sender
  - [H] drücken → Handshake selbst initiieren (falls Sender nicht startet)
  - Nach Handshake: eingehende Pakete werden automatisch entschlüsselt
"""

import serial
import os
import sys
import select
import time
from dotenv import load_dotenv
import crypto  # crypto.py im selben Ordner

# -------- KONFIGURATION (.env) --------
load_dotenv()

SERIAL_PORT = os.getenv("SERIAL_PORT", "/dev/serial0")
BAUD_RATE   = int(os.getenv("BAUD_RATE", 9600))

PREFIX_HELLO = "HELLO:"
PREFIX_ACK   = "ACK:"
PREFIX_DATA  = "DATA:"

# -------- LORA SETUP --------
ser = serial.Serial(port=SERIAL_PORT, baudrate=BAUD_RATE, timeout=0.1)

def lora_send(msg: str):
    ser.write((msg + "\r\n").encode())

def lora_readline() -> str | None:
    line = ser.readline().decode(errors="replace").strip()
    return line if line else None

def send_at(cmd: str):
    ser.write((cmd + "\r\n").encode())
    time.sleep(0.1)
    print(f"AT >> {ser.read_all().decode(errors='replace').strip()}")

# LoRa-Modul in Empfangsmodus
send_at("AT")
send_at("AT+MODE=TEST")
send_at("AT+TEST=RXLRPKT")

# -------- TASTATUR (non-blocking) --------
def key_pressed() -> str | None:
    if select.select([sys.stdin], [], [], 0)[0]:
        return sys.stdin.read(1).upper()
    return None

# -------- HANDSHAKE --------
private_key, public_key = crypto.generate_keypair()
cipher = None

def start_handshake():
    global private_key, public_key, cipher
    private_key, public_key = crypto.generate_keypair()
    cipher = None
    pub_hex = crypto.serialize_public_key(public_key)
    lora_send(PREFIX_HELLO + pub_hex)
    print(f"\n[HANDSHAKE] Public Key gesendet: {pub_hex[:16]}...")
    print("  Warte auf ACK vom Sender...")

def handle_incoming(line: str):
    global cipher

    if line.startswith(PREFIX_HELLO):
        peer_hex = line[len(PREFIX_HELLO):]
        peer_pub = crypto.deserialize_public_key(peer_hex)
        cipher = crypto.derive_shared_key(private_key, peer_pub)
        pub_hex = crypto.serialize_public_key(public_key)
        lora_send(PREFIX_ACK + pub_hex)
        print(f"\n[HANDSHAKE] HELLO empfangen → ACK gesendet. Session-Key aktiv ✓\n")

    elif line.startswith(PREFIX_ACK):
        peer_hex = line[len(PREFIX_ACK):]
        peer_pub = crypto.deserialize_public_key(peer_hex)
        cipher = crypto.derive_shared_key(private_key, peer_pub)
        print(f"[HANDSHAKE] ACK empfangen. Session-Key aktiv ✓\n")

    elif line.startswith(PREFIX_DATA):
        if cipher is None:
            print("[WARN] Daten empfangen, aber kein Session-Key – erst Handshake durchführen! [H]")
            return
        token = line[len(PREFIX_DATA):]
        plaintext = crypto.decrypt(cipher, token)
        if plaintext:
            print(f"[EMPFANGEN] ✓ {plaintext}")
        else:
            print("[EMPFANGEN] ⚠ Entschlüsselung fehlgeschlagen – falscher Key?")

    else:
        print(f"[UNBEKANNT] {line}")

# -------- HAUPTSCHLEIFE --------
print("Empfänger bereit | Warte auf LoRa-Pakete...")
print("Tasten: [H] Handshake initiieren\n")

while True:
    key = key_pressed()
    if key == "H":
        start_handshake()

    incoming = lora_readline()
    if incoming:
        handle_incoming(incoming)

    time.sleep(0.05)
