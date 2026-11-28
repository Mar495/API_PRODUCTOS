from database_pg import conectar_bd


# ==================================================
# CONSULTAR CLIENTES ACTIVOS
# ==================================================

def obtener_clientes_pg():
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                id_cliente,
                nombre,
                documento,
                telefono,
                correo,
                direccion
            FROM clientes
            WHERE activo = TRUE
            ORDER BY nombre ASC;
        """)

        clientes = cursor.fetchall()

        columnas = [
            columna.name for columna in cursor.description
        ]

        return [
            dict(zip(columnas, cliente))
            for cliente in clientes
        ]

    finally:
        conexion.close()


# ==================================================
# CREAR CLIENTE EN POSTGRESQL
# ==================================================

def crear_cliente_pg(
    nombre,
    documento,
    telefono,
    correo,
    direccion
):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            INSERT INTO clientes (
                nombre,
                documento,
                telefono,
                correo,
                direccion,
                activo
            )
            VALUES (%s, %s, %s, %s, %s, TRUE)
            RETURNING
                id_cliente,
                nombre,
                documento,
                telefono,
                correo,
                direccion,
                activo;
        """, (
            nombre,
            documento,
            telefono,
            correo,
            direccion
        ))

        cliente = cursor.fetchone()

        columnas = [
            columna.name for columna in cursor.description
        ]

        resultado = dict(zip(columnas, cliente))

        conexion.commit()

        return resultado

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()