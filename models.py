from pydantic import BaseModel, Field


class ProductoCreate(BaseModel):
    id: int = Field(gt=0)
    nombre: str = Field(min_length=2)
    descripcion: str = Field(min_length=3)
    precio: int = Field(gt=0)
    stock: int = Field(ge=0)