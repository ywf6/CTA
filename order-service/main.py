import os
import json
from datetime import datetime

import httpx
import redis
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import SessionLocal, init_db, Order
from models import OrderCreate, OrderResponse, OrderStatusUpdate

USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://localhost:8001")
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://localhost:8002")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")

app = FastAPI(title="Order Service", version="1.0.0")

redis_client = redis.Redis.from_url(REDIS_URL, decode_responses=True)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


async def verify_user(user_id: int):
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{USER_SERVICE_URL}/api/users/{user_id}")
            if response.status_code != 200:
                raise HTTPException(status_code=404, detail="User not found")
            return response.json()
        except Exception as e:
            raise HTTPException(status_code=503, detail="User service unavailable")


async def verify_product_and_price(product_id: int):
    cache_key = f"product:{product_id}"
    cached = redis_client.get(cache_key)
    
    if cached:
        return json.loads(cached)
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{PRODUCT_SERVICE_URL}/api/products/{product_id}")
            if response.status_code != 200:
                raise HTTPException(status_code=404, detail="Product not found")
            product_data = response.json()
            redis_client.setex(cache_key, 3600, json.dumps(product_data))
            return product_data
        except Exception as e:
            raise HTTPException(status_code=503, detail="Product service unavailable")


async def update_product_stock(product_id: int, quantity: int):
    async with httpx.AsyncClient() as client:
        try:
            response = await client.put(
                f"{PRODUCT_SERVICE_URL}/api/products/{product_id}/stock",
                json={"quantity": -quantity}
            )
            if response.status_code != 200:
                raise HTTPException(status_code=400, detail="Failed to update stock")
            return response.json()
        except Exception as e:
            raise HTTPException(status_code=503, detail="Product service unavailable")


@app.on_event("startup")
def startup():
    init_db()


@app.post("/api/orders", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def create_order(order: OrderCreate, db: Session = Depends(get_db)):
    await verify_user(order.user_id)
    
    product = await verify_product_and_price(order.product_id)
    
    if product["stock"] < order.quantity:
        raise HTTPException(status_code=400, detail="Insufficient stock")
    
    total_amount = product["price"] * order.quantity
    
    await update_product_stock(order.product_id, order.quantity)
    
    db_order = Order(
        user_id=order.user_id,
        product_id=order.product_id,
        quantity=order.quantity,
        total_amount=total_amount,
        status="pending"
    )
    db.add(db_order)
    db.commit()
    db.refresh(db_order)
    
    redis_client.setex(f"order:{db_order.id}", 86400, json.dumps({
        "id": db_order.id,
        "user_id": db_order.user_id,
        "product_id": db_order.product_id,
        "quantity": db_order.quantity,
        "total_amount": db_order.total_amount,
        "status": db_order.status,
        "created_at": db_order.created_at.isoformat()
    }))
    
    return db_order


@app.get("/api/orders/{order_id}", response_model=OrderResponse)
async def get_order(order_id: int, db: Session = Depends(get_db)):
    cache_key = f"order:{order_id}"
    cached = redis_client.get(cache_key)
    
    if cached:
        cached_order = json.loads(cached)
        return cached_order
    
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    
    redis_client.setex(cache_key, 86400, json.dumps({
        "id": order.id,
        "user_id": order.user_id,
        "product_id": order.product_id,
        "quantity": order.quantity,
        "total_amount": order.total_amount,
        "status": order.status,
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat()
    }))
    
    return order


@app.get("/api/orders/user/{user_id}", response_model=list[OrderResponse])
def get_user_orders(user_id: int, db: Session = Depends(get_db), skip: int = 0, limit: int = 10):
    orders = db.query(Order).filter(Order.user_id == user_id).offset(skip).limit(limit).all()
    return orders


@app.put("/api/orders/{order_id}/status", response_model=OrderResponse)
def update_order_status(order_id: int, status_update: OrderStatusUpdate, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    
    valid_statuses = ["pending", "processing", "completed", "cancelled"]
    if status_update.status not in valid_statuses:
        raise HTTPException(status_code=400, detail=f"Invalid status. Must be one of: {valid_statuses}")
    
    order.status = status_update.status
    db.commit()
    db.refresh(order)
    
    redis_client.delete(f"order:{order_id}")
    
    return order


@app.get("/api/orders")
def get_orders(db: Session = Depends(get_db), skip: int = 0, limit: int = 10, status: str | None = None):
    query = db.query(Order)
    if status:
        query = query.filter(Order.status == status)
    orders = query.offset(skip).limit(limit).all()
    return {"orders": orders, "total": len(orders)}


@app.delete("/api/orders/{order_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_order(order_id: int, db: Session = Depends(get_db)):
    order = db.query(Order).filter(Order.id == order_id).first()
    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.status not in ["pending"]:
        raise HTTPException(status_code=400, detail="Only pending orders can be deleted")
    
    db.delete(order)
    db.commit()
    
    redis_client.delete(f"order:{order_id}")
    
    return None


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8003))
    uvicorn.run(app, host="0.0.0.0", port=port)