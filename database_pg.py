import os
import psycopg
from dotenv import load_dotenv

load_dotenv()


def conectar_bd():
    database_url = os.getenv("DATABASE_URL")

    if not database_url:
        raise RuntimeError(
            "No se ha configurado la variable DATABASE_URL"
        )

    return psycopg.connect(database_url)


# Normalizar código de barras.
# Eliminar espacios y convertir códigos vacíos en None.
def normalizar_codigo_barras(codigo_barras):
    if codigo_barras is None:
        return None

    codigo = str(codigo_barras).strip()

    return codigo if codigo else None


# Consultar todos los productos.
def obtener_productos_pg():
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                id_producto,
                nombre,
                descripcion,
                precio,
                stock,
                activo,
                codigo_barras
            FROM productos
            ORDER BY id_producto;
        """)

        productos = cursor.fetchall()
        columnas = [columna.name for columna in cursor.description]

        resultado = [
            dict(zip(columnas, producto))
            for producto in productos
        ]

        cursor.close()
        return resultado

    finally:
        conexion.close()


# Consultar un producto por su ID.
def obtener_producto_pg(id_producto):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                id_producto,
                nombre,
                descripcion,
                precio,
                stock,
                activo,
                codigo_barras
            FROM productos
            WHERE id_producto = %s;
        """, (id_producto,))

        producto = cursor.fetchone()

        if producto is None:
            return None

        columnas = [columna.name for columna in cursor.description]

        return dict(zip(columnas, producto))

    finally:
        conexion.close()


# ==================================================
# BUSCAR PRODUCTO POR CÓDIGO DE BARRAS
# ==================================================

def obtener_producto_por_codigo_barras_pg(codigo_barras):
    codigo = normalizar_codigo_barras(codigo_barras)

    if codigo is None:
        return None

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                id_producto,
                id_categoria,
                nombre,
                descripcion,
                precio,
                stock,
                activo,
                codigo_barras
            FROM productos
            WHERE BTRIM(codigo_barras) = %s
              AND activo = TRUE
            LIMIT 1;
        """, (codigo,))

        producto = cursor.fetchone()

        if producto is None:
            return None

        columnas = [
            columna.name
            for columna in cursor.description
        ]

        return dict(zip(columnas, producto))

    finally:
        conexion.close()


# Crear un producto.
def insertar_producto_pg(
    nombre,
    descripcion,
    precio,
    stock,
    id_categoria,
    codigo_barras=None
):
    codigo = normalizar_codigo_barras(codigo_barras)

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            INSERT INTO productos (
                id_categoria,
                nombre,
                descripcion,
                precio,
                stock,
                activo,
                codigo_barras
            )
            VALUES (%s, %s, %s, %s, %s, TRUE, %s)
            RETURNING id_producto;
        """, (
            id_categoria,
            nombre,
            descripcion,
            precio,
            stock,
            codigo
        ))

        id_nuevo = cursor.fetchone()[0]

        conexion.commit()

        return obtener_producto_pg(id_nuevo)

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# Actualizar un producto existente.
def actualizar_producto_pg(
    id_producto,
    nombre,
    descripcion,
    precio,
    stock,
    id_categoria,
    codigo_barras=None
):
    codigo = normalizar_codigo_barras(codigo_barras)

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            UPDATE productos
            SET
                id_categoria = %s,
                nombre = %s,
                descripcion = %s,
                precio = %s,
                stock = %s,
                codigo_barras = %s
            WHERE id_producto = %s
              AND activo = TRUE
            RETURNING id_producto;
        """, (
            id_categoria,
            nombre,
            descripcion,
            precio,
            stock,
            codigo,
            id_producto
        ))

        actualizado = cursor.fetchone()

        if actualizado is None:
            conexion.rollback()
            return None

        conexion.commit()

        return obtener_producto_pg(id_producto)

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# Desactivar un producto sin borrar su registro.
def desactivar_producto_pg(id_producto):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            UPDATE productos
            SET activo = FALSE
            WHERE id_producto = %s
              AND activo = TRUE
            RETURNING id_producto;
        """, (id_producto,))

        desactivado = cursor.fetchone()

        if desactivado is None:
            conexion.rollback()
            return False

        conexion.commit()

        return True

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# Reactivar un producto que se encuentra inactivo.
def reactivar_producto_pg(id_producto):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            UPDATE productos
            SET activo = TRUE
            WHERE id_producto = %s
            AND activo = FALSE
            RETURNING id_producto;
        """, (id_producto,))

        reactivado = cursor.fetchone()

        if reactivado is None:
            conexion.rollback()
            return False

        conexion.commit()

        return True

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()