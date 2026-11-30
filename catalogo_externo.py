import requests


URL_BASE = "https://world.openfoodfacts.org/api/v3/product/"

HEADERS = {
    "User-Agent": "DrogueriaCristoRey/1.0 (Aplicacion POS)"
}


def buscar_producto_externo(codigo_barras):
    """
    Consulta un producto por código de barras
    en los catálogos abiertos de Open Facts.

    No guarda el producto en PostgreSQL.
    Solamente devuelve información para revisión.
    """

    codigo = str(codigo_barras).strip()

    if not codigo:
        return None

    url = f"{URL_BASE}{codigo}.json"

    parametros = {
        "product_type": "all"
    }

    try:
        respuesta = requests.get(
            url,
            params=parametros,
            headers=HEADERS,
            timeout=15
        )

        respuesta.raise_for_status()
        datos = respuesta.json()

        if datos.get("status") not in (1, "success"):
            return None

        producto = datos.get("product", {})

        nombre = (
            producto.get("product_name")
            or producto.get("product_name_es")
            or producto.get("generic_name")
            or producto.get("generic_name_es")
        )

        if not nombre:
            return None

        return {
            "codigo_barras": codigo,
            "nombre": nombre,
            "marca": producto.get("brands"),
            "descripcion": (
                producto.get("generic_name")
                or producto.get("generic_name_es")
            ),
            "categorias": producto.get("categories"),
            "imagen": producto.get("image_url"),
            "cantidad": producto.get("quantity"),
            "tipo_producto": producto.get("product_type"),
            "fuente": "Open Facts",
            "requiere_revision": True
        }

    except requests.exceptions.Timeout:
        raise Exception(
            "La consulta al catálogo externo tardó demasiado."
        )

    except requests.exceptions.RequestException:
        raise Exception(
            "No fue posible consultar el catálogo externo."
        )

    except ValueError:
        raise Exception(
            "El catálogo externo devolvió una respuesta inválida."
        )