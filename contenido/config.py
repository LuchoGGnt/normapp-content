"""Los datos fijos de esta edición. Si el Ministerio publica otra, se cambian aquí."""

FUENTE_URL = (
    "https://cdn.www.gob.pe/uploads/document/file/6437172/"
    "5631689-rsso-reglamento-2026.pdf?v=1774646092"
)
FUENTE_PAGINA = (
    "https://www.gob.pe/institucion/minem/informes-publicaciones/"
    "5631689-reglamento-de-seguridad-y-salud-ocupacional-en-mineria-ed-2026"
)
FUENTE_SHA256 = "ce138b295ec722316170d24d96ddebd78c2da214014d0355339d08a2fa237981"
FUENTE_CONSULTADA_EL = "2026-12-21"

NORMA = "DS-024-2016-EM"
PAIS = "PE"
ULTIMO_ARTICULO = 423
PACK_VERSION = "1.0.0-dev.1"
GENERADO_EL = "2026-12-23T00:00:00Z"
SCHEMA_VERSION = 2
MODELO_ID = "e5-small-int8"
DIMENSIONES = 384
MAX_TOKENS = 512
COBERTURA = "Artículos 1 a 423. Sin anexos ni disposiciones complementarias."

# Nombre de la clave con la que se firma. La de producción tendrá otro.
KEY_ID = "desarrollo"

MIN_APP_VERSION = "0.1.0"  # la versión de la app que ya entiende el esquema 2
DIAS_DE_VALIDEZ = 180  # cuánto se puede confiar en un manifest
ETIQUETA = f"paquete-v{PACK_VERSION}"  # nombre de la release en GitHub
URL_PAQUETE = (
    "https://github.com/LuchoGGnt/normapp-content/releases/download/"
    f"{ETIQUETA}/paquete.sqlite"
)
URL_PUBLICA = "https://luchoggnt.github.io/normapp-content"

MODELO_URL = (
    "https://huggingface.co/Xenova/multilingual-e5-small/resolve/"
    "761b726dd34fb83930e26aab4e9ac3899aa1fa78/"
)
MODELO_ARCHIVOS = {
    "onnx/model_quantized.onnx": "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193",
    "tokenizer.json": "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39",
}