# API de Productos - Droguería Cristo Rey

## Descripción

API REST desarrollada con Python y FastAPI para administrar los productos de la Droguería Cristo Rey.

La API permite consultar, registrar, actualizar y desactivar productos.


## Tecnologías

- Python
- FastAPI
- Pydantic
- SQLite
- Uvicorn
- Git
- GitHub


## Ejecución

Para ejecutar el proyecto se debe activar el entorno virtual e instalar las dependencias.

### Instalación de dependencias

```bash
pip install -r requirements.txt


## URL base

La API se ejecuta localmente en:

http://127.0.0.1:8000

## Documentación Swagger

La documentación interactiva de la API está disponible en:

http://127.0.0.1:8000/docs


## Endpoints

| Método | Endpoint | Descripción |
|---|---|---|
| GET | /api/productos | Consultar todos los productos |
| GET | /api/productos/{id} | Consultar un producto por su ID |
| POST | /api/productos | Crear un nuevo producto |
| PUT | /api/productos/{id} | Actualizar un producto existente |
| DELETE | /api/productos/{id} | Desactivar un producto |


## Persistencia de datos

La API utiliza SQLite para almacenar de forma persistente la información de los productos.

La información se mantiene en la base de datos `productos.db`.

## Eliminación lógica

La API utiliza eliminación lógica para los productos.

Cuando se realiza una solicitud DELETE, el producto no se elimina físicamente de la base de datos. En su lugar, el campo `activo` cambia de `true` a `false`.

De esta manera, el registro permanece almacenado y puede conservarse como parte del historial de información.