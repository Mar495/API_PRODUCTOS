from seguridad import encriptar_password, verificar_password

# Contraseña de prueba
password = "Prueba123"

# Generar hash
hash_generado = encriptar_password(password)

print("Hash generado correctamente:")
print(hash_generado)

# Verificar contraseña correcta
print("Contraseña correcta:",
      verificar_password(password, hash_generado))

# Verificar contraseña incorrecta
print("Contraseña incorrecta:",
      verificar_password("OtraClave456", hash_generado))