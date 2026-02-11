from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from enum import Enum

app = FastAPI(title="Ứng Dụng Đặt Cơm", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Models
class OrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    PREPARING = "preparing"
    DELIVERING = "delivering"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class MenuItem(BaseModel):
    id: int
    name: str
    description: str
    price: float
    category: str
    image_url: Optional[str] = None
    available: bool = True

class OrderItem(BaseModel):
    menu_item_id: int
    quantity: int
    note: Optional[str] = None

class CreateOrder(BaseModel):
    customer_name: str
    customer_phone: str
    delivery_address: str
    items: List[OrderItem]
    note: Optional[str] = None

class Order(BaseModel):
    id: int
    customer_name: str
    customer_phone: str
    delivery_address: str
    items: List[OrderItem]
    total_price: float
    status: OrderStatus
    note: Optional[str] = None
    created_at: datetime
    updated_at: datetime

# In-memory database
menu_items_db = [
    MenuItem(id=1, name="Cơm Tấm Sườn", description="Cơm tấm với sườn nướng, trứng ốp la", price=45000, category="Cơm", image_url="https://via.placeholder.com/300x200"),
    MenuItem(id=2, name="Cơm Gà Xối Mỡ", description="Cơm gà xối mỡ hành, kèm nước mắm gừng", price=40000, category="Cơm", image_url="https://via.placeholder.com/300x200"),
    MenuItem(id=3, name="Phở Bò", description="Phở bò tái, chín, gầu", price=50000, category="Phở", image_url="https://via.placeholder.com/300x200"),
    MenuItem(id=4, name="Bún Chả", description="Bún chả Hà Nội truyền thống", price=45000, category="Bún", image_url="https://via.placeholder.com/300x200"),
    MenuItem(id=5, name="Bánh Mì Thịt", description="Bánh mì pate, thịt nguội, rau sống", price=25000, category="Bánh Mì", image_url="https://via.placeholder.com/300x200"),
    MenuItem(id=6, name="Cơm Chiên Dương Châu", description="Cơm chiên với tôm, xúc xích, trứng", price=40000, category="Cơm", image_url="https://via.placeholder.com/300x200"),
    MenuItem(id=7, name="Mì Xào Giòn", description="Mì xào giòn với hải sản", price=55000, category="Mì", image_url="https://via.placeholder.com/300x200"),
    MenuItem(id=8, name="Trà Đá", description="Trà đá mát lạnh", price=5000, category="Nước uống", image_url="https://via.placeholder.com/300x200"),
]

orders_db = []
order_id_counter = 1

# Routes
@app.get("/")
async def root():
    return {
        "message": "Chào mừng đến với Ứng Dụng Đặt Cơm",
        "version": "1.0.0",
        "endpoints": {
            "menu": "/menu",
            "orders": "/orders",
            "docs": "/docs"
        }
    }

@app.get("/menu", response_model=List[MenuItem])
async def get_menu(category: Optional[str] = None):
    """Lấy danh sách món ăn"""
    if category:
        return [item for item in menu_items_db if item.category == category]
    return menu_items_db

@app.get("/menu/{item_id}", response_model=MenuItem)
async def get_menu_item(item_id: int):
    """Lấy chi tiết món ăn"""
    for item in menu_items_db:
        if item.id == item_id:
            return item
    raise HTTPException(status_code=404, detail="Không tìm thấy món ăn")

@app.get("/categories")
async def get_categories():
    """Lấy danh sách danh mục"""
    categories = list(set([item.category for item in menu_items_db]))
    return {"categories": categories}

@app.post("/orders", response_model=Order)
async def create_order(order: CreateOrder):
    """Tạo đơn hàng mới"""
    global order_id_counter
    
    # Tính tổng giá
    total_price = 0
    for item in order.items:
        menu_item = next((m for m in menu_items_db if m.id == item.menu_item_id), None)
        if not menu_item:
            raise HTTPException(status_code=404, detail=f"Món ăn ID {item.menu_item_id} không tồn tại")
        if not menu_item.available:
            raise HTTPException(status_code=400, detail=f"Món {menu_item.name} hiện không có sẵn")
        total_price += menu_item.price * item.quantity
    
    # Tạo đơn hàng
    now = datetime.now()
    new_order = Order(
        id=order_id_counter,
        customer_name=order.customer_name,
        customer_phone=order.customer_phone,
        delivery_address=order.delivery_address,
        items=order.items,
        total_price=total_price,
        status=OrderStatus.PENDING,
        note=order.note,
        created_at=now,
        updated_at=now
    )
    
    orders_db.append(new_order)
    order_id_counter += 1
    
    return new_order

@app.get("/orders", response_model=List[Order])
async def get_orders(status: Optional[OrderStatus] = None):
    """Lấy danh sách đơn hàng"""
    if status:
        return [order for order in orders_db if order.status == status]
    return orders_db

@app.get("/orders/{order_id}", response_model=Order)
async def get_order(order_id: int):
    """Lấy chi tiết đơn hàng"""
    for order in orders_db:
        if order.id == order_id:
            return order
    raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")

@app.put("/orders/{order_id}/status")
async def update_order_status(order_id: int, status: OrderStatus):
    """Cập nhật trạng thái đơn hàng"""
    for order in orders_db:
        if order.id == order_id:
            order.status = status
            order.updated_at = datetime.now()
            return {"message": "Cập nhật trạng thái thành công", "order": order}
    raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")

@app.delete("/orders/{order_id}")
async def cancel_order(order_id: int):
    """Hủy đơn hàng"""
    for order in orders_db:
        if order.id == order_id:
            if order.status in [OrderStatus.COMPLETED, OrderStatus.CANCELLED]:
                raise HTTPException(status_code=400, detail="Không thể hủy đơn hàng đã hoàn thành hoặc đã hủy")
            order.status = OrderStatus.CANCELLED
            order.updated_at = datetime.now()
            return {"message": "Hủy đơn hàng thành công", "order": order}
    raise HTTPException(status_code=404, detail="Không tìm thấy đơn hàng")

@app.get("/stats")
async def get_stats():
    """Thống kê đơn hàng"""
    total_orders = len(orders_db)
    total_revenue = sum(order.total_price for order in orders_db if order.status == OrderStatus.COMPLETED)
    
    status_count = {}
    for status in OrderStatus:
        status_count[status.value] = len([o for o in orders_db if o.status == status])
    
    return {
        "total_orders": total_orders,
        "total_revenue": total_revenue,
        "orders_by_status": status_count
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)