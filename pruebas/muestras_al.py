"""Paquete y clave de mentira para las pruebas de publicación."""

import sqlite3

from contenido import config, firma


def paquete_de_prueba(carpeta, version=config.PACK_VERSION):
    ruta = carpeta / "paquete.sqlite"
    db = sqlite3.connect(ruta)
    db.execute("CREATE TABLE pack_meta (clave TEXT PRIMARY KEY, valor TEXT NOT NULL)")
    datos = {"pais": "PE", "pack_version": version, "schema_version": "2"}
    datos["embedding_model_id"] = "e5-small-int8"
    db.executemany("INSERT INTO pack_meta VALUES (?, ?)", datos.items())
    db.commit()
    db.close()
    return ruta


def clave_de_prueba(carpeta, nombre="k.pem"):
    firma.crear_clave(carpeta / nombre)
    clave = firma.cargar_clave(carpeta / nombre)
    return clave, firma.publica_en_base64(clave)
