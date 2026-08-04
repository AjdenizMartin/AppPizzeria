from pydantic import BaseModel, ConfigDict


class CheckoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: int


class CheckoutResponse(BaseModel):
    url: str
