"""
crypto.py – Diffie-Hellman Schlüsselaustausch + Verschlüsselung
================================================================
Unterstützt zwei Modi, steuerbar über die .env:

  CRYPTO_MODE=simple   → Vereinfachtes DH nach Schulaufgabe
                          (p=23, g=5, Caesar-Verschlüsselung)

  CRYPTO_MODE=secure   → X25519 ECDH + Fernet (AES-128 + HMAC)
                          (Produktiv-Einsatz)

Beide Modi bieten dieselbe öffentliche Schnittstelle:
  generate_keypair()          → (private_key, public_key)
  serialize_public_key()      → str  (für LoRa-Übertragung)
  deserialize_public_key()    → public_key
  derive_shared_key()         → cipher-Objekt
  encrypt(cipher, plaintext)  → str
  decrypt(cipher, token)      → str | None
"""

import base64
import hashlib
import os
import random

from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv

load_dotenv()
CRYPTO_MODE = os.getenv("CRYPTO_MODE", "secure").strip().lower()

print(
    f"[crypto] Modus: {'🔬 Simple DH + Caesar (Schulvariante)' if CRYPTO_MODE == 'simple' else '🔒 X25519 ECDH + Fernet (Sicher)'}"
)


# ══════════════════════════════════════════════════════════════════════════════
#  MODUS: simple  –  DH nach Schulaufgabe (p=23, g=5) + Caesar
# ══════════════════════════════════════════════════════════════════════════════

DH_P = 23  # öffentlicher Parameter (Primzahl)
DH_G = 5  # öffentlicher Parameter (Basis/Generator)


class SimpleCipher:
    """Hält den Sitzungsschlüssel k und ver-/entschlüsselt per Caesar-Shift."""

    def __init__(self, k: int):
        self.k = k % 26  # Shift auf Alphabetgröße begrenzen


class SimpleDHPrivateKey:
    def __init__(self, a: int):
        self.a = a  # geheime Zahl


class SimpleDHPublicKey:
    def __init__(self, A: int):
        self.A = A  # öffentlicher DH-Wert: g^a mod p


def _simple_generate_keypair():
    a = random.randint(2, DH_P - 2)  # geheime Zahl (zufällig)
    A = pow(DH_G, a, DH_P)  # A = g^a mod p
    print(
        f"[DH simple] Geheime Zahl a={a} | Öffentlicher Key A={A}  (p={DH_P}, g={DH_G})"
    )
    return SimpleDHPrivateKey(a), SimpleDHPublicKey(A)


def _simple_serialize(pub: SimpleDHPublicKey) -> str:
    return str(pub.A)


def _simple_deserialize(s: str) -> SimpleDHPublicKey:
    return SimpleDHPublicKey(int(s.strip()))


def _simple_derive(
    priv: SimpleDHPrivateKey, peer_pub: SimpleDHPublicKey
) -> SimpleCipher:
    k = pow(peer_pub.A, priv.a, DH_P)  # k = B^a mod p
    print(f"[DH simple] Sitzungsschlüssel k = {peer_pub.A}^{priv.a} mod {DH_P} = {k}")
    return SimpleCipher(k)


def _simple_encrypt(cipher: SimpleCipher, plaintext: str) -> str:
    result = []
    for ch in plaintext.upper():
        if ch.isalpha():
            shifted = (ord(ch) - ord("A") + cipher.k) % 26
            result.append(chr(shifted + ord("A")))
        else:
            result.append(ch)  # Sonderzeichen unverändert
    return "".join(result)


def _simple_decrypt(cipher: SimpleCipher, token: str) -> str | None:
    try:
        result = []
        for ch in token.upper():
            if ch.isalpha():
                shifted = (ord(ch) - ord("A") - cipher.k) % 26
                result.append(chr(shifted + ord("A")))
            else:
                result.append(ch)
        return "".join(result)
    except Exception:
        return None


# ══════════════════════════════════════════════════════════════════════════════
#  MODUS: secure  –  X25519 ECDH + Fernet
# ══════════════════════════════════════════════════════════════════════════════

if CRYPTO_MODE == "secure":
    from cryptography.hazmat.primitives.asymmetric.x25519 import (
        X25519PrivateKey,
        X25519PublicKey,
    )
    from cryptography.hazmat.primitives.serialization import (
        Encoding,
        PublicFormat,
    )


def _secure_generate_keypair():
    priv = X25519PrivateKey.generate()
    pub = priv.public_key()
    return priv, pub


def _secure_serialize(pub) -> str:
    raw = pub.public_bytes(Encoding.Raw, PublicFormat.Raw)
    return raw.hex()


def _secure_deserialize(hex_str: str):
    return X25519PublicKey.from_public_bytes(bytes.fromhex(hex_str.strip()))


def _secure_derive(priv, peer_pub) -> Fernet:
    shared_secret = priv.exchange(peer_pub)
    key_bytes = hashlib.sha256(shared_secret).digest()
    return Fernet(base64.urlsafe_b64encode(key_bytes))


def _secure_encrypt(cipher: Fernet, plaintext: str) -> str:
    return cipher.encrypt(plaintext.encode()).decode()


def _secure_decrypt(cipher: Fernet, token: str) -> str | None:
    try:
        return cipher.decrypt(token.encode()).decode()
    except InvalidToken:
        return None


# ══════════════════════════════════════════════════════════════════════════════
#  Öffentliche Schnittstelle  –  einheitlich für beide Modi
# ══════════════════════════════════════════════════════════════════════════════


def generate_keypair():
    """Erzeugt ein neues Schlüsselpaar (privat + öffentlich)."""
    if CRYPTO_MODE == "simple":
        return _simple_generate_keypair()
    return _secure_generate_keypair()


def serialize_public_key(public_key) -> str:
    """Public Key → String für LoRa-Übertragung."""
    if CRYPTO_MODE == "simple":
        return _simple_serialize(public_key)
    return _secure_serialize(public_key)


def deserialize_public_key(s: str):
    """Empfangenen String → Public-Key-Objekt."""
    if CRYPTO_MODE == "simple":
        return _simple_deserialize(s)
    return _secure_deserialize(s)


def derive_shared_key(private_key, peer_public_key):
    """Berechnet den gemeinsamen Sitzungsschlüssel → Cipher-Objekt."""
    if CRYPTO_MODE == "simple":
        return _simple_derive(private_key, peer_public_key)
    return _secure_derive(private_key, peer_public_key)


def encrypt(cipher, plaintext: str) -> str:
    """Verschlüsselt einen Text."""
    if CRYPTO_MODE == "simple":
        return _simple_encrypt(cipher, plaintext)
    return _secure_encrypt(cipher, plaintext)


def decrypt(cipher, token: str) -> str | None:
    """Entschlüsselt einen Token. Gibt None bei Fehler zurück."""
    if CRYPTO_MODE == "simple":
        return _simple_decrypt(cipher, token)
    return _secure_decrypt(cipher, token)
