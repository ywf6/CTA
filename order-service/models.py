from pydantic import BaseModel
from datetime import datetime


class OrderCreate(BaseModel):
    user_id: int
    product_id: int
    quantity: int


class OrderResponse(BaseModel):
    id: int
    user_id: int
    product_id: int
    quantity: int
    total_amount: float
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class OrderStatusUpdate(BaseModel):
    status: str


class OrderItem(BaseModel):
    product_id: int
    quantity: int


class OrderCreateBulk(BaseModel):
    user_id: int
    items: list[OrderItem]