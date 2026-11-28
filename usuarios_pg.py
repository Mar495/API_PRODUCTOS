from database_pg import conectar_bd
from seguridad import encriptar_password



# ==================================================
# FUNCIONES AUXILIARES
# ==================================================

def convertir_a_diccionario(cursor, resultado):
    """Convierte una fila de PostgreSQL en un diccionario."""
    if resultado is None:
        return None

    columnas = [columna.name for columna in cursor.description]
    return dict(zip(columnas, resultado))


def obtener_usuario_por_nombre(usuario):
    """Consultar un usuario por su nombre de acceso."""

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                u.id_usuario,
                u.id_rol,
                u.nombre,
                u.usuario,
                u.password_hash,
                u.activo,
                r.nombre AS rol,
                r.activo AS rol_activo
            FROM usuarios AS u
            INNER JOIN roles AS r
                ON u.id_rol = r.id_rol
            WHERE u.usuario = %s;
        """, (usuario,))

        resultado = cursor.fetchone()

        return convertir_a_diccionario(cursor, resultado)

    finally:
        conexion.close()


# ==================================================
# CONSULTAR TODOS LOS USUARIOS
# ==================================================

def obtener_usuarios_pg():
    """Consultar usuarios sin devolver sus hashes de contraseña."""

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                u.id_usuario,
                u.id_rol,
                u.nombre,
                u.usuario,
                u.activo,
                r.nombre AS rol,
                r.activo AS rol_activo
            FROM usuarios AS u
            INNER JOIN roles AS r
                ON u.id_rol = r.id_rol
            ORDER BY u.id_usuario;
        """)

        resultados = cursor.fetchall()
        columnas = [columna.name for columna in cursor.description]

        return [
            dict(zip(columnas, resultado))
            for resultado in resultados
        ]

    finally:
        conexion.close()


# ==================================================
# CONSULTAR USUARIO POR ID
# ==================================================

def obtener_usuario_por_id_pg(id_usuario):
    """Consultar un usuario por su identificador."""

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                u.id_usuario,
                u.id_rol,
                u.nombre,
                u.usuario,
                u.activo,
                r.nombre AS rol,
                r.activo AS rol_activo
            FROM usuarios AS u
            INNER JOIN roles AS r
                ON u.id_rol = r.id_rol
            WHERE u.id_usuario = %s;
        """, (id_usuario,))

        resultado = cursor.fetchone()

        return convertir_a_diccionario(cursor, resultado)

    finally:
        conexion.close()


# ==================================================
# VALIDAR ROL
# ==================================================

def validar_rol_activo(cursor, id_rol):
    """Verificar que el rol exista y esté activo."""

    cursor.execute("""
        SELECT id_rol
        FROM roles
        WHERE id_rol = %s
          AND activo = TRUE;
    """, (id_rol,))

    if cursor.fetchone() is None:
        raise ValueError("El rol no existe o está desactivado.")


# ==================================================
# CREAR USUARIO
# ==================================================

def crear_usuario_pg(nombre, usuario, password, id_rol):
    """Crear un usuario con contraseña protegida."""

    nombre = nombre.strip()
    usuario = usuario.strip()

    if not nombre:
        raise ValueError("El nombre es obligatorio.")

    if not usuario:
        raise ValueError("El nombre de usuario es obligatorio.")

    if not password or len(password) < 8:
        raise ValueError("La contraseña debe tener mínimo 8 caracteres.")

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        # Validar que el nombre de usuario no esté registrado.
        cursor.execute("""
            SELECT id_usuario
            FROM usuarios
            WHERE usuario = %s;
        """, (usuario,))

        if cursor.fetchone() is not None:
            raise ValueError("Ese nombre de usuario ya está registrado.")

        # Validar que el rol exista y esté activo.
        validar_rol_activo(cursor, id_rol)

        # Generar hash seguro de la contraseña.
        password_hash = encriptar_password(password)

        cursor.execute("""
            INSERT INTO usuarios (
                id_rol,
                nombre,
                usuario,
                password_hash,
                activo
            )
            VALUES (%s, %s, %s, %s, TRUE)
            RETURNING id_usuario;
        """, (
            id_rol,
            nombre,
            usuario,
            password_hash
        ))

        id_nuevo = cursor.fetchone()[0]

        conexion.commit()

        return obtener_usuario_por_id_pg(id_nuevo)

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# ==================================================
# ACTUALIZAR USUARIO
# ==================================================

def actualizar_usuario_pg(
    id_usuario,
    nombre,
    usuario,
    id_rol
):
    """Actualizar nombre, usuario de acceso y rol."""

    nombre = nombre.strip()
    usuario = usuario.strip()

    if not nombre:
        raise ValueError("El nombre es obligatorio.")

    if not usuario:
        raise ValueError("El nombre de usuario es obligatorio.")

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        # Verificar que el usuario exista.
        cursor.execute("""
            SELECT id_usuario
            FROM usuarios
            WHERE id_usuario = %s;
        """, (id_usuario,))

        if cursor.fetchone() is None:
            return None

        # Verificar que el nombre de acceso no pertenezca
        # a otro usuario.
        cursor.execute("""
            SELECT id_usuario
            FROM usuarios
            WHERE usuario = %s
              AND id_usuario <> %s;
        """, (usuario, id_usuario))

        if cursor.fetchone() is not None:
            raise ValueError("Ese nombre de usuario ya está registrado.")

        validar_rol_activo(cursor, id_rol)

        cursor.execute("""
            UPDATE usuarios
            SET
                nombre = %s,
                usuario = %s,
                id_rol = %s
            WHERE id_usuario = %s
            RETURNING id_usuario;
        """, (
            nombre,
            usuario,
            id_rol,
            id_usuario
        ))

        actualizado = cursor.fetchone()

        if actualizado is None:
            conexion.rollback()
            return None

        conexion.commit()

        return obtener_usuario_por_id_pg(id_usuario)

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# ==================================================
# ACTIVAR / DESACTIVAR USUARIO
# ==================================================

def cambiar_estado_usuario_pg(id_usuario, activo):
    """Activar o desactivar una cuenta."""

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            UPDATE usuarios
            SET activo = %s
            WHERE id_usuario = %s
            RETURNING id_usuario;
        """, (activo, id_usuario))

        resultado = cursor.fetchone()

        if resultado is None:
            conexion.rollback()
            return False

        conexion.commit()
        return True

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# ==================================================
# CAMBIAR CONTRASEÑA
# ==================================================

def cambiar_password_usuario_pg(id_usuario, nueva_password):
    """Cambiar la contraseña de un usuario."""

    if not nueva_password or len(nueva_password) < 8:
        raise ValueError("La contraseña debe tener mínimo 8 caracteres.")

    password_hash = encriptar_password(nueva_password)

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            UPDATE usuarios
            SET password_hash = %s
            WHERE id_usuario = %s
            RETURNING id_usuario;
        """, (password_hash, id_usuario))

        resultado = cursor.fetchone()

        if resultado is None:
            conexion.rollback()
            return False

        conexion.commit()
        return True

    except Exception:
        conexion.rollback()
        raise

    finally:
        conexion.close()


# ==================================================
# CONTAR ADMINISTRADORES ACTIVOS
# ==================================================

def contar_administradores_activos():
    """Contar administradores con cuenta y rol activos."""

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT COUNT(*)
            FROM usuarios AS u
            INNER JOIN roles AS r
                ON u.id_rol = r.id_rol
            WHERE u.activo = TRUE
            AND r.activo = TRUE
            AND r.nombre = 'Administrador';
        """)

        resultado = cursor.fetchone()

        return resultado[0]

    finally:
        conexion.close()

        # ==================================================
# CONSULTAR ROL POR ID
# ==================================================

def obtener_rol_por_id_pg(id_rol):
    """Consultar el rol por su identificador."""

    conexion = conectar_bd()

    try:
        cursor = conexion.cursor()

        cursor.execute("""
            SELECT
                id_rol,
                nombre,
                activo
            FROM roles
            WHERE id_rol = %s;
        """, (id_rol,))

        resultado = cursor.fetchone()

        return convertir_a_diccionario(cursor, resultado)

    finally:
        conexion.close()