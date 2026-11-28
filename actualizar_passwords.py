from getpass import getpass
from pwdlib import PasswordHash
from database_pg import conectar_bd

# Generador seguro de hashes Argon2
password_hash = PasswordHash.recommended()

# Contraseñas temporales para las cuentas de prueba
password_admin = "AdminDemo#2026"
password_empleado = "EmpleadoDemo#2026"

# Generar hashes
hash_admin = password_hash.hash(password_admin)
hash_empleado = password_hash.hash(password_empleado)

conexion = conectar_bd()

try:
    cursor = conexion.cursor()

    cursor.execute("""
        UPDATE usuarios
        SET password_hash = %s
        WHERE usuario = %s;
    """, (hash_admin, "admin_prueba"))

    cursor.execute("""
        UPDATE usuarios
        SET password_hash = %s
        WHERE usuario = %s;
    """, (hash_empleado, "empleado_prueba"))

    conexion.commit()

    print("Contraseñas actualizadas correctamente.")
    print("Administrador:", "admin_prueba")
    print("Empleado:", "empleado_prueba")

except Exception as error:
    conexion.rollback()
    print("Error al actualizar las contraseñas:", error)

finally:
    conexion.close()