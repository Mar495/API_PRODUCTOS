from database_pg import conectar_bd


# Consultar todas las categorias.
def obtener_categorias_pg():
    conexion = conectar_bd()

    try:
        with conexion.cursor() as cursor:
            cursor.execute("""
                SELECT id_categoria, nombre, descripcion, activo
                FROM categorias
                ORDER BY id_categoria;
            """)

            filas = cursor.fetchall()
            columnas = [columna.name for columna in cursor.description]

            return [
                dict(zip(columnas, fila))
                for fila in filas
            ]

    finally:
        conexion.close()


# Consultar una categoria por su ID.
def obtener_categoria_pg(id_categoria):
    conexion = conectar_bd()

    try:
        with conexion.cursor() as cursor:
            cursor.execute("""
                SELECT id_categoria, nombre, descripcion, activo
                FROM categorias
                WHERE id_categoria = %s;
            """, (id_categoria,))

            fila = cursor.fetchone()

            if fila is None:
                return None

            columnas = [columna.name for columna in cursor.description]
            return dict(zip(columnas, fila))

    finally:
        conexion.close()


# Crear una categoria.
def insertar_categoria_pg(nombre, descripcion):
    conexion = conectar_bd()

    try:
        with conexion.cursor() as cursor:
            cursor.execute("""
                INSERT INTO categorias (nombre, descripcion, activo)
                VALUES (%s, %s, TRUE)
                RETURNING id_categoria;
            """, (nombre, descripcion))

            id_nuevo = cursor.fetchone()[0]

        conexion.commit()
        return obtener_categoria_pg(id_nuevo)

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# Actualizar una categoria activa.
def actualizar_categoria_pg(id_categoria, nombre, descripcion):
    conexion = conectar_bd()

    try:
        with conexion.cursor() as cursor:
            cursor.execute("""
                UPDATE categorias
                SET nombre = %s,
                    descripcion = %s
                WHERE id_categoria = %s
                  AND activo = TRUE
                RETURNING id_categoria;
            """, (nombre, descripcion, id_categoria))

            fila = cursor.fetchone()

            if fila is None:
                conexion.rollback()
                return None

        conexion.commit()
        return obtener_categoria_pg(id_categoria)

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# Desactivar una categoria.
def desactivar_categoria_pg(id_categoria):
    conexion = conectar_bd()

    try:
        with conexion.cursor() as cursor:
            # Evitar desactivar categorias que tengan
            # productos activos asociados.
            cursor.execute("""
                SELECT EXISTS (
                    SELECT 1
                    FROM productos
                    WHERE id_categoria = %s
                      AND activo = TRUE
                );
            """, (id_categoria,))

            tiene_productos_activos = cursor.fetchone()[0]

            if tiene_productos_activos:
                conexion.rollback()
                return False

            cursor.execute("""
                UPDATE categorias
                SET activo = FALSE
                WHERE id_categoria = %s
                  AND activo = TRUE
                RETURNING id_categoria;
            """, (id_categoria,))

            fila = cursor.fetchone()

            if fila is None:
                conexion.rollback()
                return False

        conexion.commit()
        return True

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()