"""Seed test data: users, stores, multi-store inventory & sales."""
import random
from datetime import date, timedelta

from auth import hash_password
from app import create_app
from models import OrderRecord, RawMaterial, SalesRecord, Store, StoreInventory, User, db

STORES = [
    {"store_code": "STORE001", "name": "浦东旗舰店", "region": "上海", "address": "浦东新区张杨路100号"},
    {"store_code": "STORE002", "name": "徐汇商圈店", "region": "上海", "address": "徐汇区漕溪北路200号"},
    {"store_code": "STORE003", "name": "静安社区店", "region": "上海", "address": "静安区南京西路300号"},
]

USERS = [
    {
        "username": "admin",
        "password": "Admin@123",
        "display_name": "系统管理员",
        "role": "admin",
        "stores": ["STORE001", "STORE002", "STORE003"],
    },
    {
        "username": "buyer",
        "password": "Buyer@123",
        "display_name": "张采购",
        "role": "procurement_manager",
        "stores": ["STORE001", "STORE002", "STORE003"],
    },
    {
        "username": "store001",
        "password": "Store@123",
        "display_name": "李店长",
        "role": "store_manager",
        "stores": ["STORE001"],
    },
    {
        "username": "store002",
        "password": "Store@123",
        "display_name": "王店长",
        "role": "store_manager",
        "stores": ["STORE002"],
    },
]

MATERIALS = [
    {
        "sku_code": "VEG001",
        "name": "生菜",
        "name_en": "Lettuce",
        "category": "蔬菜",
        "unit": "kg",
        "shelf_life_days": 3,
        "unit_cost": 8.5,
        "supplier_lead_time_days": 2,
        "is_perishable": True,
    },
    {
        "sku_code": "VEG002",
        "name": "番茄",
        "name_en": "Tomato",
        "category": "蔬菜",
        "unit": "kg",
        "shelf_life_days": 5,
        "unit_cost": 6.0,
        "supplier_lead_time_days": 2,
        "is_perishable": True,
    },
    {
        "sku_code": "MEAT001",
        "name": "鸡胸肉",
        "name_en": "Chicken Breast",
        "category": "肉类",
        "unit": "kg",
        "shelf_life_days": 5,
        "unit_cost": 22.0,
        "supplier_lead_time_days": 3,
        "is_perishable": True,
    },
    {
        "sku_code": "MEAT002",
        "name": "猪里脊",
        "name_en": "Pork Loin",
        "category": "肉类",
        "unit": "kg",
        "shelf_life_days": 4,
        "unit_cost": 28.0,
        "supplier_lead_time_days": 3,
        "is_perishable": True,
    },
    {
        "sku_code": "DRY001",
        "name": "大米",
        "name_en": "Rice",
        "category": "干货",
        "unit": "kg",
        "shelf_life_days": 180,
        "unit_cost": 4.5,
        "supplier_lead_time_days": 5,
        "is_perishable": False,
    },
    {
        "sku_code": "DRY002",
        "name": "食用油",
        "name_en": "Cooking Oil",
        "category": "干货",
        "unit": "L",
        "shelf_life_days": 365,
        "unit_cost": 12.0,
        "supplier_lead_time_days": 4,
        "is_perishable": False,
    },
]

# 各门店各 SKU 库存配置 (current, in_transit, safety, max_cap)
STORE_INVENTORY = {
    "STORE001": {
        "VEG001": (25, 10, 30, 80),
        "VEG002": (45, 0, 25, 100),
        "MEAT001": (18, 15, 20, 120),
        "MEAT002": (12, 0, 18, 90),
        "DRY001": (200, 50, 80, 500),
        "DRY002": (60, 20, 40, 200),
    },
    "STORE002": {
        "VEG001": (15, 5, 25, 60),
        "VEG002": (30, 10, 20, 80),
        "MEAT001": (22, 8, 18, 100),
        "MEAT002": (8, 0, 15, 70),
        "DRY001": (150, 30, 60, 400),
        "DRY002": (45, 10, 35, 150),
    },
    "STORE003": {
        "VEG001": (20, 0, 22, 55),
        "VEG002": (35, 5, 18, 75),
        "MEAT001": (14, 12, 16, 90),
        "MEAT002": (10, 5, 14, 65),
        "DRY001": (120, 40, 50, 350),
        "DRY002": (50, 15, 30, 120),
    },
}

BASE_DAILY = {"VEG001": 18, "VEG002": 12, "MEAT001": 15, "MEAT002": 10, "DRY001": 8, "DRY002": 3}

# 门店需求系数（模拟不同商圈）
STORE_DEMAND_FACTOR = {"STORE001": 1.2, "STORE002": 1.0, "STORE003": 0.85}


def seed():
    app = create_app()
    with app.app_context():
        db.drop_all()
        db.create_all()

        store_map = {}
        for s in STORES:
            store = Store(**s)
            db.session.add(store)
            db.session.flush()
            store_map[s["store_code"]] = store

        material_map = {}
        for m in MATERIALS:
            material = RawMaterial(**m)
            db.session.add(material)
            db.session.flush()
            material_map[m["sku_code"]] = material

        for store_code, inv_config in STORE_INVENTORY.items():
            store = store_map[store_code]
            for sku, (cur, transit, safety, cap) in inv_config.items():
                db.session.add(
                    StoreInventory(
                        store_id=store.id,
                        material_id=material_map[sku].id,
                        current_stock=cur,
                        in_transit_qty=transit,
                        safety_stock=safety,
                        max_warehouse_capacity=cap,
                    )
                )

        for u in USERS:
            user = User(
                username=u["username"],
                password_hash=hash_password(u["password"]),
                display_name=u["display_name"],
                role=u["role"],
            )
            for sc in u["stores"]:
                user.stores.append(store_map[sc])
            db.session.add(user)

        random.seed(42)
        today = date.today()
        start = today - timedelta(days=59)

        for store_code, factor in STORE_DEMAND_FACTOR.items():
            store = store_map[store_code]
            for sku, base in BASE_DAILY.items():
                material = material_map[sku]
                for i in range(60):
                    d = start + timedelta(days=i)
                    qty = base * factor * (1.1 if d.weekday() >= 5 else 1.0)
                    qty *= random.uniform(0.85, 1.15)

                    is_anomaly = False
                    note = None
                    if i == 45 and sku == "VEG001" and store_code == "STORE001":
                        qty = 0
                        is_anomaly = True
                        note = "台风闭店"

                    db.session.add(
                        SalesRecord(
                            store_id=store.id,
                            material_id=material.id,
                            sale_date=d,
                            quantity=round(qty, 2),
                            is_anomaly=is_anomaly,
                            note=note,
                        )
                    )

        db.session.add(
            OrderRecord(
                store_id=store_map["STORE001"].id,
                material_id=material_map["DRY001"].id,
                order_type="executed",
                order_qty=100,
                reorder_point=80,
                optimal_order_qty=100,
                forecast_demand=56,
                lead_time_days=5,
                reason="常规周期补货",
                status="received",
                created_by="admin",
            )
        )

        db.session.commit()
        print(f"Seeded {len(STORES)} stores, {len(MATERIALS)} materials, {len(USERS)} users.")
        print("Test accounts:")
        for u in USERS:
            print(f"  {u['username']} / {u['password']}  ({u['role']})")


if __name__ == "__main__":
    seed()
