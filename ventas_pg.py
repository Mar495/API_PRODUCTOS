from decimal import Decimal
from database_pg import conectar_bd


# ============================================================
# REGISTRAR UNA VENTA Y DESCONTAR EL INVENTARIO
# ============================================================

def registrar_venta(
    id_cliente,
    id_usuario,
    productos,
    forma_pago="CONTADO",
    medio_pago="EFECTIVO",
    dinero_recibido=None
):
    if not productos:
        raise ValueError(
            "La venta debe contener al menos un producto"
        )

    forma_pago = str(forma_pago).strip().upper()
    medio_pago = str(medio_pago).strip().upper()

    if forma_pago != "CONTADO":
        raise ValueError(
            "Por ahora solamente se permiten ventas de contado"
        )

    medios_validos = ["EFECTIVO", "TRANSFERENCIA"]

    if medio_pago not in medios_validos:
        raise ValueError("Medio de pago no válido")

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        # Verificar que el cliente exista y esté activo.
        cursor.execute("""
            SELECT id_cliente
            FROM clientes
            WHERE id_cliente = %s
              AND activo = TRUE;
        """, (id_cliente,))

        if cursor.fetchone() is None:
            raise ValueError("Cliente no encontrado o inactivo")

        # Verificar que el usuario exista y esté activo.
        cursor.execute("""
            SELECT id_usuario
            FROM usuarios
            WHERE id_usuario = %s
              AND activo = TRUE;
        """, (id_usuario,))

        if cursor.fetchone() is None:
            raise ValueError("Usuario no encontrado o inactivo")

        total = Decimal("0.00")
        detalles = []

        # Registrar inicialmente la venta.
        cursor.execute("""
            INSERT INTO ventas (
                id_cliente,
                id_usuario,
                total,
                estado,
                archivada
            )
            VALUES (%s, %s, %s, %s, FALSE)
            RETURNING id_venta, fecha;
        """, (
            id_cliente,
            id_usuario,
            total,
            "Completada"
        ))

        venta = cursor.fetchone()
        id_venta = venta[0]
        fecha = venta[1]

        # Procesar cada producto vendido.
        for item in productos:

            id_producto = item["id_producto"]
            cantidad = item["cantidad"]

            if not isinstance(cantidad, int) or cantidad <= 0:
                raise ValueError(
                    "La cantidad debe ser un entero mayor que cero"
                )

            # Bloquear el producto para evitar cambios simultáneos.
            cursor.execute("""
                SELECT nombre, precio, stock
                FROM productos
                WHERE id_producto = %s
                  AND activo = TRUE
                FOR UPDATE;
            """, (id_producto,))

            producto = cursor.fetchone()

            if producto is None:
                raise ValueError(
                    f"El producto con ID {id_producto} "
                    "no existe o está inactivo"
                )

            nombre = producto[0]
            precio = Decimal(str(producto[1]))
            stock_anterior = producto[2]

            if stock_anterior < cantidad:
                raise ValueError(
                    f"Existencias insuficientes para {nombre}. "
                    f"Stock disponible: {stock_anterior}"
                )

            subtotal = precio * cantidad
            total += subtotal

            stock_nuevo = stock_anterior - cantidad

            # Guardar detalle de la venta.
            cursor.execute("""
                INSERT INTO detalle_ventas (
                    id_venta,
                    id_producto,
                    cantidad,
                    precio_unitario,
                    subtotal
                )
                VALUES (%s, %s, %s, %s, %s);
            """, (
                id_venta,
                id_producto,
                cantidad,
                precio,
                subtotal
            ))

            # Descontar existencias.
            cursor.execute("""
                UPDATE productos
                SET stock = %s
                WHERE id_producto = %s;
            """, (stock_nuevo, id_producto))

            # Registrar salida en el historial de inventario.
            cursor.execute("""
                INSERT INTO movimientos_inventario (
                    id_producto,
                    tipo,
                    cantidad,
                    stock_anterior,
                    stock_nuevo,
                    motivo
                )
                VALUES (%s, %s, %s, %s, %s, %s);
            """, (
                id_producto,
                "SALIDA",
                cantidad,
                stock_anterior,
                stock_nuevo,
                f"Venta #{id_venta}"
            ))

            detalles.append({
                "id_producto": id_producto,
                "producto": nombre,
                "cantidad": cantidad,
                "precio_unitario": float(precio),
                "subtotal": float(subtotal),
                "stock_anterior": stock_anterior,
                "stock_nuevo": stock_nuevo
            })

        # ------------------------------------------------
        # VALIDAR Y CALCULAR LOS DATOS DEL PAGO
        # ------------------------------------------------

        if dinero_recibido is None:
            dinero_recibido = total

        dinero_recibido = Decimal(str(dinero_recibido))

        if dinero_recibido < 0:
            raise ValueError(
                "El dinero recibido no puede ser negativo"
            )

        if dinero_recibido < total:
            faltante = total - dinero_recibido

            raise ValueError(
                f"Dinero insuficiente. Faltan ${faltante}"
            )

        if medio_pago == "TRANSFERENCIA":

            if dinero_recibido != total:
                raise ValueError(
                    "Para transferencia, el dinero recibido "
                    "debe ser igual al total de la venta"
                )

            cambio_devuelto = Decimal("0.00")

        else:
            cambio_devuelto = dinero_recibido - total

        # ------------------------------------------------
        # ACTUALIZAR TOTAL Y DATOS DEL PAGO
        # ------------------------------------------------

        cursor.execute("""
            UPDATE ventas
            SET
                total = %s,
                forma_pago = %s,
                medio_pago = %s,
                dinero_recibido = %s,
                cambio_devuelto = %s
            WHERE id_venta = %s;
        """, (
            total,
            forma_pago,
            medio_pago,
            dinero_recibido,
            cambio_devuelto,
            id_venta
        ))

        conexion.commit()

        return {
            "mensaje": "Venta registrada correctamente",
            "id_venta": id_venta,
            "id_cliente": id_cliente,
            "id_usuario": id_usuario,
            "fecha": fecha,
            "total": float(total),
            "forma_pago": forma_pago,
            "medio_pago": medio_pago,
            "dinero_recibido": float(dinero_recibido),
            "cambio_devuelto": float(cambio_devuelto),
            "estado": "Completada",
            "archivada": False,
            "detalles": detalles
        }

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# ============================================================
# CONSULTAR HISTORIAL DE VENTAS
# ============================================================

def obtener_ventas(
    busqueda=None,
    desde=None,
    hasta=None,
    archivadas=False
):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        consulta = """
            SELECT
                v.id_venta,
                v.id_cliente,
                c.nombre AS cliente,
                v.id_usuario,
                u.nombre AS usuario,
                v.fecha,
                v.total,
                v.estado,
                v.archivada
            FROM ventas v
            INNER JOIN clientes c
                ON v.id_cliente = c.id_cliente
            INNER JOIN usuarios u
                ON v.id_usuario = u.id_usuario
            WHERE 1 = 1
              AND v.archivada = %s
        """

        parametros = [archivadas]

        if busqueda and busqueda.strip():
            consulta += """
                AND (
                    CAST(v.id_venta AS TEXT) ILIKE %s
                    OR c.nombre ILIKE %s
                )
            """

            termino = f"%{busqueda.strip()}%"
            parametros.extend([termino, termino])

        if desde:
            consulta += """
                AND v.fecha::date >= %s
            """
            parametros.append(desde)

        if hasta:
            consulta += """
                AND v.fecha::date <= %s
            """
            parametros.append(hasta)

        consulta += """
            ORDER BY v.fecha DESC, v.id_venta DESC;
        """

        cursor.execute(consulta, tuple(parametros))

        ventas = cursor.fetchall()

        columnas = [
            columna.name for columna in cursor.description
        ]

        resultado = []

        for venta in ventas:
            registro = dict(zip(columnas, venta))

            if registro.get("total") is not None:
                registro["total"] = float(registro["total"])

            resultado.append(registro)

        return resultado

    finally:
        conexion.close()


# ============================================================
# CONSULTAR LOS DETALLES DE UNA VENTA
# ============================================================

def obtener_detalle_venta(id_venta):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                d.id_detalle_venta,
                d.id_venta,
                d.id_producto,
                p.nombre AS producto,
                d.cantidad,
                d.precio_unitario,
                d.subtotal
            FROM detalle_ventas d
            INNER JOIN productos p
                ON d.id_producto = p.id_producto
            WHERE d.id_venta = %s
            ORDER BY d.id_detalle_venta;
        """, (id_venta,))

        detalles = cursor.fetchall()

        columnas = [
            columna.name for columna in cursor.description
        ]

        resultado = []

        for detalle in detalles:
            registro = dict(zip(columnas, detalle))

            if registro.get("precio_unitario") is not None:
                registro["precio_unitario"] = float(
                    registro["precio_unitario"]
                )

            if registro.get("subtotal") is not None:
                registro["subtotal"] = float(
                    registro["subtotal"]
                )

            resultado.append(registro)

        return resultado

    finally:
        conexion.close()


# ============================================================
# ARCHIVAR UNA VENTA
# ============================================================

def archivar_venta(id_venta):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            UPDATE ventas
            SET archivada = TRUE
            WHERE id_venta = %s
              AND archivada = FALSE
            RETURNING id_venta;
        """, (id_venta,))

        venta = cursor.fetchone()

        if venta is None:
            raise ValueError(
                "La venta no existe o ya se encuentra archivada"
            )

        conexion.commit()

        return {
            "mensaje": "Venta archivada correctamente",
            "id_venta": venta[0],
            "archivada": True
        }

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# ============================================================
# REACTIVAR UNA VENTA ARCHIVADA
# ============================================================

def reactivar_venta(id_venta):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            UPDATE ventas
            SET archivada = FALSE
            WHERE id_venta = %s
              AND archivada = TRUE
            RETURNING id_venta;
        """, (id_venta,))

        venta = cursor.fetchone()

        if venta is None:
            raise ValueError(
                "La venta no existe o ya se encuentra activa"
            )

        conexion.commit()

        return {
            "mensaje": "Venta reactivada correctamente",
            "id_venta": venta[0],
            "archivada": False
        }

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# ============================================================
# GENERAR DATOS DEL COMPROBANTE DE VENTA
# ============================================================

def obtener_comprobante_venta(id_venta):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        # Consultar encabezado de la venta.
        cursor.execute("""
            SELECT
                v.id_venta,
                v.fecha,
                v.total,
                v.estado,
                v.archivada,
                v.forma_pago,
                v.medio_pago,
                v.dinero_recibido,
                v.cambio_devuelto,
                c.id_cliente,
                c.nombre AS cliente,
                c.documento,
                c.telefono,
                c.correo,
                c.direccion,
                u.id_usuario,
                u.nombre AS usuario
            FROM ventas v
            INNER JOIN clientes c
                ON v.id_cliente = c.id_cliente
            INNER JOIN usuarios u
                ON v.id_usuario = u.id_usuario
            WHERE v.id_venta = %s;
        """, (id_venta,))

        venta = cursor.fetchone()

        if not venta:
            return None

        columnas_venta = [
            columna.name for columna in cursor.description
        ]

        venta = dict(zip(columnas_venta, venta))

        # Convertir importes a números compatibles con JSON.
        for campo in (
            "total",
            "dinero_recibido",
            "cambio_devuelto"
        ):
            if venta.get(campo) is not None:
                venta[campo] = float(venta[campo])

        # Consultar productos de la venta.
        cursor.execute("""
            SELECT
                dv.id_producto,
                p.nombre AS producto,
                p.codigo_barras,
                dv.cantidad,
                dv.precio_unitario,
                dv.subtotal
            FROM detalle_ventas dv
            INNER JOIN productos p
                ON dv.id_producto = p.id_producto
            WHERE dv.id_venta = %s
            ORDER BY dv.id_detalle_venta ASC;
        """, (id_venta,))

        filas_detalles = cursor.fetchall()

        columnas_detalles = [
            columna.name for columna in cursor.description
        ]

        detalles = []

        for fila in filas_detalles:
            detalle = dict(zip(columnas_detalles, fila))

            if detalle.get("precio_unitario") is not None:
                detalle["precio_unitario"] = float(
                    detalle["precio_unitario"]
                )

            if detalle.get("subtotal") is not None:
                detalle["subtotal"] = float(
                    detalle["subtotal"]
                )

            detalles.append(detalle)

        return {
            "venta": venta,
            "detalles": detalles
        }

    except Exception as error:
        print(
            f"Error al obtener comprobante de venta: {error}"
        )
        raise

    finally:
        conexion.close()


        # ============================================================
# REPORTE MENSUAL DE VENTAS
# ============================================================

def obtener_reporte_ventas_mensuales(anio):
    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                EXTRACT(MONTH FROM fecha)::INTEGER AS mes,
                COALESCE(SUM(total), 0) AS total_ventas,
                COUNT(id_venta) AS cantidad_ventas
            FROM ventas
            WHERE EXTRACT(YEAR FROM fecha) = %s
              AND estado = 'Completada'
              AND archivada = FALSE
            GROUP BY EXTRACT(MONTH FROM fecha)
            ORDER BY mes;
        """, (anio,))

        filas = cursor.fetchall()

        # Inicializar los doce meses.
        meses = [
            {
                "mes": mes,
                "nombre_mes": nombre,
                "total_ventas": 0.0,
                "cantidad_ventas": 0
            }
            for mes, nombre in enumerate([
                "Enero", "Febrero", "Marzo",
                "Abril", "Mayo", "Junio",
                "Julio", "Agosto", "Septiembre",
                "Octubre", "Noviembre", "Diciembre"
            ], start=1)
        ]

        for fila in filas:
            numero_mes = fila[0]
            meses[numero_mes - 1]["total_ventas"] = float(fila[1])
            meses[numero_mes - 1]["cantidad_ventas"] = fila[2]

        total_general = sum(
            mes["total_ventas"] for mes in meses
        )

        cantidad_general = sum(
            mes["cantidad_ventas"] for mes in meses
        )

        promedio = (
            total_general / cantidad_general
            if cantidad_general > 0 else 0
        )

        mes_mayor = max(
            meses,
            key=lambda mes: mes["total_ventas"]
        )

        if total_general == 0:
            mes_mayor = None

        return {
            "anio": anio,
            "total_general": total_general,
            "cantidad_general": cantidad_general,
            "promedio_venta": round(promedio, 2),
            "mes_mayor_ventas": mes_mayor,
            "meses": meses
        }

    finally:
        conexion.close()