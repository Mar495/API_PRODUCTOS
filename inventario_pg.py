from database_pg import conectar_bd


# Registrar una entrada, salida o ajuste de inventario.
def registrar_movimiento(
    id_producto,
    tipo,
    cantidad,
    motivo=None
):
    tipo = tipo.upper()

    if tipo not in ("ENTRADA", "SALIDA", "AJUSTE"):
        raise ValueError("Tipo de movimiento no válido")

    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor que cero")

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        # Bloquear el producto mientras se actualiza el stock.
        cursor.execute("""
            SELECT stock
            FROM productos
            WHERE id_producto = %s
              AND activo = TRUE
            FOR UPDATE;
        """, (id_producto,))

        resultado = cursor.fetchone()

        if resultado is None:
            raise ValueError("Producto no encontrado o inactivo")

        stock_anterior = resultado[0]

        if tipo == "ENTRADA":
            stock_nuevo = stock_anterior + cantidad

        elif tipo == "SALIDA":
            stock_nuevo = stock_anterior - cantidad

            if stock_nuevo < 0:
                raise ValueError(
                    "No hay existencias suficientes"
                )

        else:
            stock_nuevo = cantidad

        # Actualizar las existencias.
        cursor.execute("""
            UPDATE productos
            SET stock = %s
            WHERE id_producto = %s;
        """, (stock_nuevo, id_producto))

        # Guardar el historial del movimiento.
        cursor.execute("""
            INSERT INTO movimientos_inventario (
                id_producto,
                tipo,
                cantidad,
                stock_anterior,
                stock_nuevo,
                motivo
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING id_movimiento, fecha;
        """, (
            id_producto,
            tipo,
            cantidad,
            stock_anterior,
            stock_nuevo,
            motivo
        ))

        movimiento = cursor.fetchone()

        conexion.commit()

        return {
            "id_movimiento": movimiento[0],
            "id_producto": id_producto,
            "tipo": tipo,
            "cantidad": cantidad,
            "stock_anterior": stock_anterior,
            "stock_nuevo": stock_nuevo,
            "motivo": motivo,
            "fecha": movimiento[1]
        }

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# Consultar el historial completo de movimientos.
def obtener_movimientos():
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                m.id_movimiento,
                m.id_producto,
                p.nombre AS producto,
                m.tipo,
                m.cantidad,
                m.stock_anterior,
                m.stock_nuevo,
                m.motivo,
                m.fecha
            FROM movimientos_inventario m
            INNER JOIN productos p
                ON p.id_producto = m.id_producto
            ORDER BY m.fecha DESC, m.id_movimiento DESC;
        """)

        movimientos = cursor.fetchall()
        columnas = [
            columna.name for columna in cursor.description
        ]

        return [
            dict(zip(columnas, movimiento))
            for movimiento in movimientos
        ]

    finally:
        conexion.close()


# Consultar los movimientos de un producto específico.
def obtener_movimientos_producto(id_producto):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                id_movimiento,
                id_producto,
                tipo,
                cantidad,
                stock_anterior,
                stock_nuevo,
                motivo,
                fecha
            FROM movimientos_inventario
            WHERE id_producto = %s
            ORDER BY fecha DESC, id_movimiento DESC;
        """, (id_producto,))

        movimientos = cursor.fetchall()
        columnas = [
            columna.name for columna in cursor.description
        ]

        return [
            dict(zip(columnas, movimiento))
            for movimiento in movimientos
        ]

    finally:
        conexion.close()