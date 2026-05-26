"""
ChainCater OptiFlow - SQLAlchemy database models.
"""
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# 用户-门店 多对多
user_stores = db.Table(
    "user_stores",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id"), primary_key=True),
    db.Column("store_id", db.Integer, db.ForeignKey("stores.id"), primary_key=True),
)


class User(db.Model):
    """系统用户。"""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    display_name = db.Column(db.String(128))
    role = db.Column(db.String(32), nullable=False, default="store_manager")
    # admin | procurement_manager | warehouse_admin | store_manager
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    stores = db.relationship("Store", secondary=user_stores, back_populates="users")

    def to_dict(self, include_stores=False):
        data = {
            "id": self.id,
            "username": self.username,
            "display_name": self.display_name or self.username,
            "role": self.role,
            "is_active": self.is_active,
        }
        if include_stores:
            data["stores"] = [s.to_dict() for s in self.stores if s.is_active]
        return data


class Store(db.Model):
    """门店表。"""

    __tablename__ = "stores"

    id = db.Column(db.Integer, primary_key=True)
    store_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    name = db.Column(db.String(128), nullable=False)
    region = db.Column(db.String(64))
    address = db.Column(db.String(256))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    users = db.relationship("User", secondary=user_stores, back_populates="stores")
    inventories = db.relationship("StoreInventory", back_populates="store", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "store_code": self.store_code,
            "name": self.name,
            "region": self.region,
            "address": self.address,
            "is_active": self.is_active,
        }


class RawMaterial(db.Model):
    """原材料主数据（全局 SKU 目录）。"""

    __tablename__ = "raw_materials"

    id = db.Column(db.Integer, primary_key=True)
    sku_code = db.Column(db.String(32), unique=True, nullable=False, index=True)
    name = db.Column(db.String(128), nullable=False)
    name_en = db.Column(db.String(128))
    category = db.Column(db.String(64), nullable=False)
    unit = db.Column(db.String(16), nullable=False, default="kg")
    shelf_life_days = db.Column(db.Integer, nullable=False, default=7)
    unit_cost = db.Column(db.Float, nullable=False, default=0.0)
    supplier_lead_time_days = db.Column(db.Integer, nullable=False, default=3)
    is_perishable = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    order_records = db.relationship("OrderRecord", back_populates="material", lazy="dynamic")
    store_inventories = db.relationship("StoreInventory", back_populates="material", lazy="dynamic")

    def to_dict(self, store_inventory=None):
        base = {
            "id": self.id,
            "sku_code": self.sku_code,
            "name": self.name,
            "name_en": self.name_en,
            "category": self.category,
            "unit": self.unit,
            "shelf_life_days": self.shelf_life_days,
            "unit_cost": self.unit_cost,
            "supplier_lead_time_days": self.supplier_lead_time_days,
            "is_perishable": self.is_perishable,
        }
        if store_inventory:
            base.update(store_inventory.to_dict())
        return base


class StoreInventory(db.Model):
    """门店级库存（多门店核心表）。"""

    __tablename__ = "store_inventories"
    __table_args__ = (db.UniqueConstraint("store_id", "material_id", name="uq_store_material"),)

    id = db.Column(db.Integer, primary_key=True)
    store_id = db.Column(db.Integer, db.ForeignKey("stores.id"), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id"), nullable=False)
    current_stock = db.Column(db.Float, nullable=False, default=0.0)
    in_transit_qty = db.Column(db.Float, nullable=False, default=0.0)
    safety_stock = db.Column(db.Float, nullable=False, default=0.0)
    reorder_point = db.Column(db.Float, nullable=False, default=0.0)
    max_warehouse_capacity = db.Column(db.Float, nullable=False, default=1000.0)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    store = db.relationship("Store", back_populates="inventories")
    material = db.relationship("RawMaterial", back_populates="store_inventories")

    def to_dict(self):
        return {
            "store_id": self.store.store_code if self.store else None,
            "current_stock": self.current_stock,
            "in_transit_qty": self.in_transit_qty,
            "safety_stock": self.safety_stock,
            "reorder_point": self.reorder_point,
            "max_warehouse_capacity": self.max_warehouse_capacity,
            "available_stock": self.current_stock + self.in_transit_qty,
        }


class OrderRecord(db.Model):
    """订货记录表。"""

    __tablename__ = "order_records"

    id = db.Column(db.Integer, primary_key=True)
    store_id = db.Column(db.Integer, db.ForeignKey("stores.id"), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id"), nullable=False)
    order_type = db.Column(db.String(32), nullable=False, default="recommendation")
    order_qty = db.Column(db.Float, nullable=False)
    reorder_point = db.Column(db.Float)
    optimal_order_qty = db.Column(db.Float)
    forecast_demand = db.Column(db.Float)
    lead_time_days = db.Column(db.Integer)
    reason = db.Column(db.Text)
    status = db.Column(db.String(32), nullable=False, default="draft")
    created_by = db.Column(db.String(64), default="system")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    store = db.relationship("Store")
    material = db.relationship("RawMaterial", back_populates="order_records")

    def to_dict(self):
        return {
            "id": self.id,
            "store_code": self.store.store_code if self.store else None,
            "material_id": self.material_id,
            "material_name": self.material.name if self.material else None,
            "sku_code": self.material.sku_code if self.material else None,
            "order_type": self.order_type,
            "order_qty": self.order_qty,
            "reorder_point": self.reorder_point,
            "optimal_order_qty": self.optimal_order_qty,
            "forecast_demand": self.forecast_demand,
            "lead_time_days": self.lead_time_days,
            "reason": self.reason,
            "status": self.status,
            "created_by": self.created_by,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SalesRecord(db.Model):
    """销售/消耗记录（按门店）。"""

    __tablename__ = "sales_records"
    __table_args__ = (db.UniqueConstraint("store_id", "material_id", "sale_date", name="uq_store_material_date"),)

    id = db.Column(db.Integer, primary_key=True)
    store_id = db.Column(db.Integer, db.ForeignKey("stores.id"), nullable=False)
    material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id"), nullable=False)
    sale_date = db.Column(db.Date, nullable=False, index=True)
    quantity = db.Column(db.Float, nullable=False)
    is_anomaly = db.Column(db.Boolean, default=False)
    note = db.Column(db.String(256))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    store = db.relationship("Store")
    material = db.relationship("RawMaterial")

    def to_dict(self):
        return {
            "id": self.id,
            "store_code": self.store.store_code if self.store else None,
            "material_id": self.material_id,
            "sale_date": self.sale_date.isoformat(),
            "quantity": self.quantity,
            "is_anomaly": self.is_anomaly,
            "note": self.note,
        }
