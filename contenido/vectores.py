"""Convierte textos en vectores con el mismo modelo que lleva la app."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from .config import MAX_TOKENS

PREFIJO_PASAJE = "passage: "
PREFIJO_CONSULTA = "query: "


class Modelo:
    def __init__(self, carpeta: Path):
        self.tok = Tokenizer.from_file(str(carpeta / "tokenizer.json"))
        opciones = ort.SessionOptions()
        opciones.log_severity_level = 3
        opciones.intra_op_num_threads = 1  # mismo resultado en cada ejecución
        self.sesion = ort.InferenceSession(
            str(carpeta / "model_quantized.onnx"), opciones, providers=["CPUExecutionProvider"]
        )
        self.entradas = {e.name for e in self.sesion.get_inputs()}

    def contar_tokens(self, texto: str, prefijo: str = PREFIJO_PASAJE) -> int:
        return len(self.tok.encode(prefijo + texto).ids)


    def vector(self, texto: str, prefijo: str = PREFIJO_PASAJE) -> np.ndarray:
        """Un texto -> vector de longitud 1. De uno en uno: sin relleno."""
        ids = self.tok.encode(prefijo + texto).ids
        if len(ids) > MAX_TOKENS:
            raise ValueError(f"El texto tiene {len(ids)} tokens: se cortaría")
        entrada = np.array([ids], dtype=np.int64)
        datos = {"input_ids": entrada, "attention_mask": np.ones_like(entrada)}
        if "token_type_ids" in self.entradas:
            datos["token_type_ids"] = np.zeros_like(entrada)
        oculto = self.sesion.run(None, datos)[0]
        medio = oculto[0].mean(axis=0)
        return (medio / np.linalg.norm(medio)).astype(np.float32)


def cuantizar(v: np.ndarray) -> tuple[bytes, float]:
    """v ≈ q × escala, con q entre -127 y 127 (un byte por número)."""
    escala = float(np.abs(v).max()) / 127.0 or 1.0
    q = np.clip(np.rint(v / escala), -127, 127).astype(np.int8)
    return q.tobytes(), escala
