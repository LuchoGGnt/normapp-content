"""Pruebas de la lectura: clasificar, unir y estructurar."""

import pytest
from muestras import NORMA_CORTA, cuerpo, nota, titulo

from contenido import clasificar, estructura, fuente
from contenido.texto import normalizar_busqueda, unir, vocabulario


def test_une_una_palabra_cortada():
    assert unir(["la ocu-", "rrencia"], set()) == "la ocurrencia"


def test_conserva_el_guion_de_una_compuesta():
    conocidas = vocabulario(["personal pre-profesional"])
    assert unir(["es pre-", "profesional"], conocidas) == "es pre-profesional"


def test_une_siglas_cortadas():
    assert unir(["el OSI-", "NERGMIN"], set()) == "el OSINERGMIN"


def test_normaliza_tildes_y_mayusculas():
    assert normalizar_busqueda("Señalización") == "senalizacion"


def test_reconoce_los_dos_estilos_de_articulo():
    assert clasificar.inicio_de_articulo(cuerpo("ART. 7.- Texto"))[0] == 7
    assert clasificar.inicio_de_articulo(cuerpo("Artículo 418.- Todo"))[0] == 418


def test_una_cita_no_es_el_inicio_de_un_articulo():
    assert clasificar.inicio_de_articulo(cuerpo("artículo 45 del reglamento")) is None


def test_un_encabezado_exige_letra_grande():
    assert clasificar.nivel_de_encabezado(titulo("Subcapítulo II", 9.0)) == "subcapitulo"
    assert clasificar.nivel_de_encabezado(cuerpo("CAPÍTULO II")) is None


def test_reconoce_la_nota():
    assert clasificar.es_inicio_de_nota(nota("(Definición modificada por D.S. N° 1)"))
    assert not clasificar.es_inicio_de_nota(cuerpo("(Artículo sin negrita)"))


def test_arma_secciones_y_articulos():
    norma = estructura.estructurar(NORMA_CORTA)
    assert [s.rotulo for s in norma.secciones] == [
        "TÍTULO PRIMERO - GESTIÓN DEL SECTOR",
        "CAPÍTULO I - DISPOSICIONES GENERALES",
    ]
    assert [a.numero for a in norma.articulos] == [1, 2]
    assert norma.sueltas == []


def test_el_articulo_queda_limpio_y_con_su_nota():
    primero = estructura.estructurar(NORMA_CORTA).articulos[0]
    assert primero.texto.startswith("El presente reglamento busca prevenir la ocurrencia")
    assert len(primero.notas) == 1
    assert primero.texto.endswith(primero.notas[0])
    assert primero.seccion == 2


def test_no_entra_lo_que_va_despues_del_articulado():
    ultimo = estructura.estructurar(NORMA_CORTA).articulos[-1]
    assert ultimo.texto.endswith("no un artículo nuevo.")
    assert "Esto no entra" not in ultimo.texto


def test_la_cabecera_de_pagina_no_se_cuela():
    ultimo = estructura.estructurar(NORMA_CORTA).articulos[-1]
    assert "Reglamento de Seguridad 002" not in ultimo.texto


def test_se_niega_con_un_pdf_distinto(tmp_path):
    archivo = tmp_path / "otro.pdf"
    archivo.write_bytes(b"no es el reglamento")
    with pytest.raises(ValueError, match="no es el esperado"):
        fuente.comprobar_fuente(archivo, "0" * 64)
