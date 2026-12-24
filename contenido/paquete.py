"""Escribe el archivo SQLite que leerá la app."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from . import config
from .contexto import ruta_de, texto_indexado
from .estructura import Articulo, Norma
from .registro import decretos_de
from .texto import normalizar_busqueda
from .trocear import MAX_PALABRAS, Trozo, dividir
from .vectores import cuantizar

_TABLAS_NORMA = """
CREATE TABLE pack_meta (clave TEXT PRIMARY KEY, valor TEXT NOT NULL);
CREATE TABLE norma (
  id INTEGER PRIMARY KEY, codigo TEXT NOT NULL, pais TEXT NOT NULL,
  tipo TEXT, publicada_el TEXT, url_oficial TEXT
);
CREATE TABLE seccion (
  id INTEGER PRIMARY KEY, padre_id INTEGER REFERENCES seccion(id),
  norma_id INTEGER NOT NULL REFERENCES norma(id),
  nivel TEXT NOT NULL, rotulo TEXT NOT NULL, orden INTEGER NOT NULL
);
CREATE TABLE articulo (
  id INTEGER PRIMARY KEY, clave_estable TEXT NOT NULL UNIQUE,
  norma_id INTEGER NOT NULL REFERENCES norma(id),
  seccion_id INTEGER REFERENCES seccion(id),
  numero TEXT NOT NULL, orden INTEGER NOT NULL
);
CREATE TABLE articulo_version (
  id INTEGER PRIMARY KEY, articulo_id INTEGER NOT NULL REFERENCES articulo(id),
  texto TEXT NOT NULL, vigente_desde TEXT, vigente_hasta TEXT,
  norma_modificatoria_id INTEGER REFERENCES norma(id)
);
"""


_TABLAS_BUSQUEDA = """
CREATE TABLE chunk (
  id INTEGER PRIMARY KEY, articulo_version_id INTEGER NOT NULL REFERENCES articulo_version(id),
  orden INTEGER NOT NULL, etiqueta TEXT, texto TEXT NOT NULL, n_tokens INTEGER
);
CREATE VIRTUAL TABLE chunk_fts USING fts5(
  texto_normalizado, tokenize = 'unicode61 remove_diacritics 2'
);
CREATE TABLE chunk_vec (
  chunk_id INTEGER PRIMARY KEY REFERENCES chunk(id),
  vec_int8 BLOB NOT NULL, escala REAL NOT NULL
);
CREATE TABLE sinonimo (
  clave TEXT NOT NULL, termino TEXT NOT NULL, PRIMARY KEY (clave, termino)
);
CREATE INDEX idx_articulo_numero ON articulo(numero);
CREATE INDEX idx_chunk_version ON chunk(articulo_version_id);
"""


def trozos_que_caben(a: Articulo, ruta: str, modelo) -> list[tuple[Trozo, str, int]]:
    """(trozo, texto indexado, tokens). Si algo no cabe, parte más fino."""
    maximo = MAX_PALABRAS
    while maximo >= 50:
        trozos = dividir(a.texto, maximo)
        indexados = [texto_indexado(t, trozos, ruta) for t in trozos]
        tokens = [modelo.contar_tokens(x) for x in indexados]
        if max(tokens) <= config.MAX_TOKENS:
            return list(zip(trozos, indexados, tokens, strict=True))
        maximo -= 50
    raise ValueError(f"art. {a.numero}: no hay forma de que quepa en el modelo")


def _insertar_normas(db: sqlite3.Connection, decretos: list[dict]) -> dict[str, int]:
    db.execute(
        "INSERT INTO norma VALUES (1, ?, ?, 'reglamento', NULL, ?)",
        (config.NORMA, config.PAIS, config.FUENTE_PAGINA),
    )
    ids = {}
    for numero, d in enumerate(decretos, start=2):
        db.execute(
            "INSERT INTO norma VALUES (?, ?, ?, 'modificatoria', ?, ?)",
            (numero, d["codigo"], config.PAIS, d["publicada_el"], d["url_oficial"]),
        )
        ids[d["codigo"]] = numero
    return ids


def _insertar_secciones(db: sqlite3.Connection, norma: Norma) -> None:
    for s in norma.secciones:
        db.execute(
            "INSERT INTO seccion VALUES (?, ?, 1, ?, ?, ?)",
            (s.id, s.padre, s.nivel, s.rotulo, s.id),
        )


def _insertar_articulo(db, a: Articulo, clave: str, decreto: int | None) -> None:
    db.execute(
        "INSERT INTO articulo VALUES (?, ?, 1, ?, ?, ?)",
        (a.numero, clave, a.seccion, str(a.numero), a.numero),
    )
    db.execute(
        "INSERT INTO articulo_version VALUES (?, ?, ?, NULL, NULL, ?)",
        (a.numero, a.numero, a.texto, decreto),
    )


def _insertar_trozo(db, chunk_id: int, articulo: int, trozo, indexado, tokens, modelo):
    db.execute(
        "INSERT INTO chunk VALUES (?, ?, ?, ?, ?, ?)",
        (chunk_id, articulo, trozo.orden, trozo.etiqueta, trozo.texto, tokens),
    )
    db.execute(
        "INSERT INTO chunk_fts (rowid, texto_normalizado) VALUES (?, ?)",
        (chunk_id, normalizar_busqueda(indexado)),
    )
    vector, escala = cuantizar(modelo.vector(indexado))
    db.execute("INSERT INTO chunk_vec VALUES (?, ?, ?)", (chunk_id, vector, escala))


def leer_sinonimos(ruta: Path) -> list[tuple[str, str]]:
    """De `sinonimos.tsv` (clave ⇥ valor|valor|…) a pares sin repetir."""
    pares: dict[tuple[str, str], None] = {}
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.strip():
            clave, valores = linea.split("\t")
            for valor in valores.split("|"):
                pares[(normalizar_busqueda(clave), normalizar_busqueda(valor))] = None
    return list(pares)


def meta() -> dict[str, str]:
    return {
        "schema_version": str(config.SCHEMA_VERSION),
        "pack_version": config.PACK_VERSION,
        "pais": config.PAIS,
        "embedding_model_id": config.MODELO_ID,
        "embedding_dim": str(config.DIMENSIONES),
        "quant_scheme": "int8_por_vector",
        "generado_el": config.GENERADO_EL,
        "fuente_url": config.FUENTE_URL,
        "fuente_sha256": config.FUENTE_SHA256,
        "fuente_consultada_el": config.FUENTE_CONSULTADA_EL,
        "contexto_chunk": "capitulo+subcapitulo+preambulo40",
        "revision_humana": "0",
        "cobertura": config.COBERTURA,
    }


def construir(ruta: Path, norma: Norma, claves, decretos, sinonimos, modelo) -> int:
    """Crea el paquete desde cero y devuelve cuántos trozos tiene."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.unlink(missing_ok=True)
    secciones = {s.id: s for s in norma.secciones}
    db = sqlite3.connect(ruta)
    try:
        db.executescript(_TABLAS_NORMA + _TABLAS_BUSQUEDA)
        ids_decreto = _insertar_normas(db, decretos)
        _insertar_secciones(db, norma)
        chunk_id = 0
        for a in norma.articulos:
            citados = decretos_de(a.notas)
            decreto = ids_decreto[citados[-1]] if citados else None
            _insertar_articulo(db, a, claves[str(a.numero)], decreto)
            for trozo, indexado, tokens in trozos_que_caben(a, ruta_de(a.seccion, secciones), modelo):
                chunk_id += 1
                _insertar_trozo(db, chunk_id, a.numero, trozo, indexado, tokens, modelo)
        db.executemany("INSERT INTO sinonimo VALUES (?, ?)", sinonimos)
        db.executemany("INSERT INTO pack_meta VALUES (?, ?)", meta().items())
        db.execute("INSERT INTO chunk_fts(chunk_fts) VALUES ('optimize')")
        db.execute(f"PRAGMA user_version = {config.SCHEMA_VERSION}")
        db.commit()
        db.execute("VACUUM")
    finally:
        db.close()
    return chunk_id
