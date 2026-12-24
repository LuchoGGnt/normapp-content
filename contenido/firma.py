"""Firma Ed25519 del paquete (formato probado en la PoC-6)."""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

DOMINIO_PAQUETE = b"NORMAPP-PACK-V1\x00"


def mensaje_de(paquete: Path) -> bytes:
    """Lo que se firma: una marca de uso y la huella del archivo."""
    return DOMINIO_PAQUETE + hashlib.sha256(paquete.read_bytes()).digest()


def crear_clave(ruta: Path) -> None:
    """Clave de PRUEBA, sin contraseña. La de producción no se crea así."""
    if ruta.exists():
        raise FileExistsError(f"{ruta} ya existe: no se sobrescribe una clave")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    pem = Ed25519PrivateKey.generate().private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    ruta.write_bytes(pem)


def cargar_clave(ruta: Path) -> Ed25519PrivateKey:
    clave = serialization.load_pem_private_key(ruta.read_bytes(), password=None)
    if not isinstance(clave, Ed25519PrivateKey):
        raise TypeError(f"{ruta} no es una clave Ed25519")
    return clave


def publica_en_base64(clave: Ed25519PrivateKey) -> str:
    """Los 32 bytes de la clave pública: es lo que llevará la app."""
    crudos = clave.public_key().public_bytes(
        serialization.Encoding.Raw, serialization.PublicFormat.Raw
    )
    return base64.b64encode(crudos).decode("ascii")


def firmar(paquete: Path, clave: Ed25519PrivateKey, key_id: str) -> Path:
    firma = base64.b64encode(clave.sign(mensaje_de(paquete))).decode("ascii")
    destino = paquete.with_suffix(".firma.json")
    destino.write_text(
        json.dumps({"alg": "ed25519", "key_id": key_id, "valor": firma}) + "\n",
        encoding="utf-8",
    )
    return destino


def verificar(paquete: Path, firma: Path, publica_b64: str) -> None:
    """Lanza `InvalidSignature` si el paquete o la firma se alteraron."""
    datos = json.loads(firma.read_text(encoding="utf-8"))
    if datos["alg"] != "ed25519":
        raise ValueError(f"algoritmo no admitido: {datos['alg']}")
    publica = Ed25519PublicKey.from_public_bytes(base64.b64decode(publica_b64))
    publica.verify(base64.b64decode(datos["valor"]), mensaje_de(paquete))
