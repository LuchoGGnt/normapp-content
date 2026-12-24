"""Comprobaciones automáticas. No sustituyen la revisión humana."""

from __future__ import annotations

from .estructura import Norma
from .registro import decretos_de

ESPERADO = {"titulo": 5, "capitulo": 57, "subcapitulo": 60}


def problemas(norma: Norma, ultimo: int, decretos_conocidos: set[str]) -> list[str]:
    """Lista de problemas. Vacía si todo está bien."""
    hallados: list[str] = []
    numeros = [a.numero for a in norma.articulos]
    if numeros != list(range(1, ultimo + 1)):
        hallados.append(f"los artículos no van del 1 al {ultimo} sin saltos")
    for nivel, cuantos in ESPERADO.items():
        real = sum(s.nivel == nivel for s in norma.secciones)
        if real != cuantos:
            hallados.append(f"se esperaban {cuantos} secciones «{nivel}» y hay {real}")
    if norma.sueltas:
        hallados.append(f"líneas sin colocar: {norma.sueltas[:3]}")
    return hallados + _problemas_de_texto(norma, decretos_conocidos)


def _problemas_de_texto(norma: Norma, decretos_conocidos: set[str]) -> list[str]:
    hallados: list[str] = []
    for a in norma.articulos:
        if len(a.texto) < 20:
            hallados.append(f"art. {a.numero}: texto casi vacío")
        if a.seccion is None:
            hallados.append(f"art. {a.numero}: sin sección")
        if "Ministerio de Energía y Minas 0" in a.texto:
            hallados.append(f"art. {a.numero}: quedó una cabecera de página")
        desconocidos = set(decretos_de(a.notas)) - decretos_conocidos
        if desconocidos:
            hallados.append(f"art. {a.numero}: decreto sin registrar {desconocidos}")
    return hallados
