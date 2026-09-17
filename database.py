
import sqlite3

def conectar_bd():
    conexion = sqlite3.connect("productos.db")
    conexion.row_factory = sqlite3.Row
    return conexion


def crear_tabla():
    conexion = conectar_bd()
    conexion.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY,
            nombre TEXT NOT NULL,
            descripcion TEXT NOT NULL,
            precio INTEGER NOT NULL,
            stock INTEGER NOT NULL,
            activo BOOLEAN NOT NULL DEFAULT 1
        )
    """)
    conexion.commit()
    conexion.close()


def insertar_producto(id, nombre, descripcion, precio, stock):
    conexion = conectar_bd()

    conexion.execute(
        """
        INSERT INTO productos
        (id, nombre, descripcion, precio, stock, activo)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (id, nombre, descripcion, precio, stock, True)
    )

    conexion.commit()
    conexion.close()


def cargar_datos_iniciales():
    conexion = conectar_bd()

    cantidad = conexion.execute(
        "SELECT COUNT(*) FROM productos"
    ).fetchone()[0]

    if cantidad == 0:
        productos_iniciales = [
            (1, "Acetaminofen", 5000, True),
            (2, "Ibuprofeno", 8000, True),
            (3, "Alcohol", 4000, True)
        ]

        conexion.executemany(
            """
            INSERT INTO productos (id, nombre, precio, activo)
            VALUES (?, ?, ?, ?)
            """,
            productos_iniciales
        )

        conexion.commit()

    conexion.close()


def obtener_productos():
    conexion = conectar_bd()

    productos = conexion.execute(
        "SELECT * FROM productos"
    ).fetchall()

    conexion.close()

    resultado = []

    for producto in productos:
        datos = dict(producto)
        datos["activo"] = bool(datos["activo"])
        resultado.append(datos)

    return resultado



def obtener_producto_por_id(id):
    conexion = conectar_bd()

    producto = conexion.execute(
        "SELECT * FROM productos WHERE id = ?",
        (id,)
    ).fetchone()

    conexion.close()

    if producto:
        datos = dict(producto)
        datos["activo"] = bool(datos["activo"])
        return datos

    return None

def actualizar_producto(id, nombre, descripcion, precio, stock):
    conexion = conectar_bd()

    resultado = conexion.execute(
        """
        UPDATE productos
        SET nombre = ?, descripcion = ?, precio = ?, stock = ?
        WHERE id = ?
        """,
        (nombre, descripcion, precio, stock, id)
    )

    conexion.commit()
    conexion.close()

    return resultado.rowcount > 0


def desactivar_producto(id):
    conexion = conectar_bd()

    resultado = conexion.execute(
        """
        UPDATE productos
        SET activo = 0
        WHERE id = ?
        """,
        (id,)
    )

    conexion.commit()
    conexion.close()

    return resultado.rowcount > 0


def actualizar_tabla():
    conexion = conectar_bd()

    columnas = conexion.execute(
        "PRAGMA table_info(productos)"
    ).fetchall()

    nombres_columnas = [columna["name"] for columna in columnas]

    if "descripcion" not in nombres_columnas:
        conexion.execute(
            """
            ALTER TABLE productos
            ADD COLUMN descripcion TEXT NOT NULL DEFAULT ''
            """
        )

    if "stock" not in nombres_columnas:
        conexion.execute(
            """
            ALTER TABLE productos
            ADD COLUMN stock INTEGER NOT NULL DEFAULT 0
            """
        )

    conexion.commit()
    conexion.close()