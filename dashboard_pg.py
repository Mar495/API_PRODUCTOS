from database_pg import conectar_bd


def obtener_resumen_dashboard_pg():
    conexion = None
    cursor = None

    try:
        conexion = conectar_bd()
        cursor = conexion.cursor()

        # 1. Ventas activas registradas durante el día actual.
        cursor.execute("""
            SELECT COALESCE(SUM(total), 0)
            FROM ventas
            WHERE fecha >= CURRENT_DATE
              AND fecha < CURRENT_DATE + INTERVAL '1 day'
              AND archivada = FALSE;
        """)

        ventas_hoy = cursor.fetchone()[0] or 0

        # 2. Cantidad de productos activos.
        cursor.execute("""
            SELECT COUNT(*)
            FROM productos
            WHERE activo = TRUE;
        """)

        productos = cursor.fetchone()[0] or 0

        # 3. Cantidad de productos activos con stock bajo.
        # Se considera stock bajo: 5 unidades o menos.
        cursor.execute("""
            SELECT COUNT(*)
            FROM productos
            WHERE activo = TRUE
              AND stock <= 5;
        """)

        stock_bajo = cursor.fetchone()[0] or 0

        # 4. Obtener el detalle de los productos con stock bajo.
        cursor.execute("""
            SELECT
                id_producto,
                nombre,
                codigo_barras,
                stock
            FROM productos
            WHERE activo = TRUE
              AND stock <= 5
            ORDER BY stock ASC, nombre ASC;
        """)

        productos_stock_bajo = cursor.fetchall()

        columnas = [
            columna.name
            for columna in cursor.description
        ]

        lista_stock_bajo = [
            dict(zip(columnas, producto))
            for producto in productos_stock_bajo
        ]

        # 5. Cantidad de usuarios activos.
        cursor.execute("""
            SELECT COUNT(*)
            FROM usuarios
            WHERE activo = TRUE;
        """)

        usuarios = cursor.fetchone()[0] or 0

        return {
            "ventas_hoy": float(ventas_hoy),
            "productos": int(productos),
            "stock_bajo": int(stock_bajo),
            "productos_stock_bajo": lista_stock_bajo,
            "usuarios": int(usuarios)
        }

    finally:
        if cursor is not None:
            cursor.close()

        if conexion is not None:
            conexion.close()