"""Líneas inventadas que imitan el PDF: así las pruebas no necesitan el archivo."""

from contenido.fuente import Linea


def cuerpo(texto: str, tam: float = 8.0, letra: str = "Calibri", arriba: float = 100) -> Linea:
    return Linea(pagina=1, x0=43.0, arriba=arriba, tam=tam, letra=letra, texto=texto)


def titulo(texto: str, tam: float = 11.0) -> Linea:
    return cuerpo(texto, tam, "Arial-BoldMT")


def nota(texto: str) -> Linea:
    return cuerpo(texto, 6.0, "Arial-BoldMT")


NORMA_CORTA = [
    cuerpo("Reglamento de Seguridad 001", 7.0, "Calibri-Italic", arriba=16),
    titulo("TÍTULO PRIMERO"),
    titulo("GESTIÓN DEL SECTOR"),
    titulo("CAPÍTULO I", 9.0),
    titulo("DISPOSICIONES GENERALES", 9.0),
    cuerpo("ART. 1.- El presente reglamento busca prevenir la ocu-"),
    cuerpo("rrencia de accidentes."),
    nota("(Artículo modificado por D.S. N° 023-2017-EM art. 1)."),
    cuerpo("ART. 2.- Se debe cumplir lo siguiente:"),
    cuerpo("a) Usar casco."),
    cuerpo("Reglamento de Seguridad 002", 7.0, "Calibri-Italic", arriba=16),
    cuerpo("b) Usar botas."),
    cuerpo("ART. 9.- es una cita, no un artículo nuevo."),
    cuerpo("23", 10.0, "Arial-Black", arriba=436),
    titulo("DISPOSICIÓN COMPLEMENTARIA FINAL", 9.0),
    cuerpo("ÚNICA.- Esto no entra."),
]
