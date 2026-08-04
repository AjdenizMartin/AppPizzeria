from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_serializer


class ProductBase(BaseModel):
    name: str = Field(max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    price: Decimal = Field(ge=0)
    category: str = Field(max_length=100)
    image_url: str | None = Field(default=None, max_length=500)
    is_available: bool = True
    is_active: bool = True

    @field_serializer("price")
    def serialize_price(self, value: Decimal) -> float:
        return float(value)


class ProductRead(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class ProductDeleteResponse(BaseModel):
    message: str
