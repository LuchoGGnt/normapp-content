# normapp-content

Programa en Python que convierte el PDF oficial del Reglamento de Seguridad y Salud Ocupacional en Minería (Perú, D.S. 024-2016-EM) en el paquete de datos de **NormApp**, una aplicación para consultarlo sin internet.

> [!WARNING]
> **Texto extraído automáticamente, sin revisión humana.** Puede contener errores u omisiones. Verifique siempre en la [fuente oficial](https://www.gob.pe/institucion/minem/informes-publicaciones/5631689-reglamento-de-seguridad-y-salud-ocupacional-en-mineria-ed-2026). Esto **no** es una publicación oficial del Ministerio de Energía y Minas ni de ninguna otra entidad.

## Estado

Versión de desarrollo (`1.0.0-dev.1`), firmada con una clave de prueba.

- **Incluye:** artículos 1 a 423.
- **No incluye:** anexos ni disposiciones complementarias.
- Las fechas de vigencia de las modificatorias están **por verificar**.

## Qué hace

1. Comprueba que el PDF es exactamente la edición esperada (SHA-256).
2. Lee el texto y lo ordena en secciones y artículos, solo con reglas (sin modelos de lenguaje).
3. Valida el resultado y, si algo no cuadra, no genera nada.
4. Divide los artículos en trozos y calcula un vector de cada uno.
5. Guarda todo en `paquete.sqlite` y lo firma (Ed25519).

## Requisitos

- Python 3.12 y [uv](https://docs.astral.sh/uv/).
- El PDF oficial, **que no está en este repositorio**: se descarga de la [fuente oficial](https://www.gob.pe/institucion/minem/informes-publicaciones/5631689-reglamento-de-seguridad-y-salud-ocupacional-en-mineria-ed-2026).
- El modelo, **que tampoco está**: `tokenizer.json` y `onnx/model_quantized.onnx` de [Xenova/multilingual-e5-small](https://huggingface.co/Xenova/multilingual-e5-small), ambos dentro de la carpeta `modelo/`.

## Uso

Desde la carpeta del repositorio (PowerShell):

```powershell
uv run pytest -q
uv run python -m contenido ruta\al\reglamento.pdf
```

El resultado queda en `salida/`. Si no existe `claves/desarrollo.pem`, el programa se detiene; para crear una clave de prueba, añade `--crear-clave`. Las carpetas `claves/`, `modelo/` y `salida/` nunca se suben al repositorio.

## Fuente del texto## Publicación

El *workflow* **Publicar paquete** se lanza a mano y exige aprobación antes de firmar. Deja el paquete en las *releases* y el [manifest](https://luchoggnt.github.io/normapp-content/manifest.json) firmado en GitHub Pages. Para comprobar lo publicado:

    uv run python -m contenido.comprobar

## Fuente del texto

El texto del reglamento **no es obra de este proyecto** y la licencia del código no lo cubre. Según la nota de la propia publicación, es de libre distribución citando la fuente así:

> «Reglamento de Seguridad y Salud Ocupacional en Minería», D.S. 024-2016-EM, edición abril de 2026. Ministerio de Energía y Minas del Perú.

## Licencia

© 2026 Luis André del Carpio Villacrés (LuchoGGnt) y Lithman Adolfo Morales Rivera.

El código y el trabajo propio de este repositorio se publican bajo la **GNU Affero General Public License, versión 3 o posterior** (AGPL-3.0-or-later). El texto completo está en [`LICENSE`](LICENSE). Se entrega sin ninguna garantía.

- La licencia **no** cubre el texto del reglamento (ver «Fuente del texto»).
- La licencia **no** autoriza a presentar otra versión como la oficial de NormApp ni a usar ese nombre para ella.
- Por ahora no se aceptan contribuciones externas.

## Repositorios relacionados

La aplicación Android (`normapp-app`) y la documentación (`normapp-docs`) son privadas.
