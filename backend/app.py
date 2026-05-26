"""Flask application factory and API routes."""
import io
import os
from datetime import datetime

import pandas as pd
from flask import Flask, g, jsonify, request, send_file
from flask_cors import CORS
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas

from auth import (
    create_token,
    get_accessible_store_codes,
    login_required,
    resolve_store_id,
    verify_password,
)
from model import MaterialContext, clean_sales_data, run_inventory_model
from models import OrderRecord, RawMaterial, SalesRecord, Store, StoreInventory, User, db


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-chaincater-optiflow"),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL", "sqlite:///chaincater_optiflow.db"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        UPLOAD_FOLDER=os.path.join(os.path.dirname(__file__), "uploads"),
    )
    if config:
        app.config.update(config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    CORS(
        app,
        resources={r"/api/*": {"origins": "*"}},
        supports_credentials=True,
        allow_headers=["Content-Type", "Authorization", "X-Store-Id"],
    )

    with app.app_context():
        db.create_all()

    register_routes(app)
    return app


def _get_store_by_code(store_code: str) -> Store | None:
    return Store.query.filter_by(store_code=store_code, is_active=True).first()


def _materials_for_store(store_code: str) -> list[dict]:
    store = _get_store_by_code(store_code)
    if not store:
        return []
    result = []
    for material in RawMaterial.query.all():
        inv = StoreInventory.query.filter_by(store_id=store.id, material_id=material.id).first()
        if inv:
            data = material.to_dict(store_inventory=inv)
            data["store_code"] = store_code
            result.append(data)
    return result


def register_routes(app):
    # ── 认证 ──────────────────────────────────────────────
    @app.route("/api/auth/login", methods=["POST"])
    def login():
        payload = request.get_json(silent=True) or {}
        username = (payload.get("username") or "").strip()
        password = payload.get("password") or ""

        if not username or not password:
            return jsonify({"error": "请输入用户名和密码"}), 400

        user = User.query.filter_by(username=username).first()
        if not user or not verify_password(user.password_hash, password):
            return jsonify({"error": "用户名或密码错误"}), 401
        if not user.is_active:
            return jsonify({"error": "账户已禁用"}), 403

        token = create_token(user)
        stores = [
            s.to_dict()
            for s in Store.query.filter(Store.store_code.in_(get_accessible_store_codes(user))).all()
        ]
        return jsonify(
            {
                "token": token,
                "user": user.to_dict(),
                "stores": stores,
            }
        )

    @app.route("/api/auth/me", methods=["GET"])
    @login_required
    def me():
        user = g.current_user
        stores = [
            s.to_dict()
            for s in Store.query.filter(Store.store_code.in_(get_accessible_store_codes(user))).all()
        ]
        return jsonify({"user": user.to_dict(), "stores": stores})

    @app.route("/api/stores", methods=["GET"])
    @login_required
    def list_stores():
        codes = get_accessible_store_codes(g.current_user)
        stores = Store.query.filter(Store.store_code.in_(codes), Store.is_active.is_(True)).all()
        return jsonify([s.to_dict() for s in stores])

    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify({"status": "ok", "service": "ChainCater OptiFlow"})

    # ── 业务 API（需登录 + 门店）──────────────────────────
    @app.route("/api/materials", methods=["GET"])
    @login_required
    def list_materials():
        store_code, err = resolve_store_id(g.current_user)
        if err:
            return err
        return jsonify(_materials_for_store(store_code))

    @app.route("/api/dashboard", methods=["GET"])
    @login_required
    def dashboard():
        store_code, err = resolve_store_id(g.current_user)
        if err:
            return err

        materials = _materials_for_store(store_code)
        total_stock_value = sum(m["current_stock"] * m["unit_cost"] for m in materials)
        low_stock = [
            m for m in materials if m["current_stock"] + m["in_transit_qty"] <= m["safety_stock"]
        ]
        store = _get_store_by_code(store_code)

        return jsonify(
            {
                "store_code": store_code,
                "store_name": store.name if store else store_code,
                "inventory_turnover_rate": 4.2,
                "stockout_rate": round(len(low_stock) / max(len(materials), 1) * 100, 1),
                "total_materials": len(materials),
                "total_stock_value": round(total_stock_value, 2),
                "low_stock_count": len(low_stock),
                "materials_summary": materials[:10],
            }
        )

    @app.route("/api/upload_data", methods=["POST"])
    @login_required
    def upload_data():
        store_code, err = resolve_store_id(g.current_user)
        if err:
            return err

        store = _get_store_by_code(store_code)
        if not store:
            return jsonify({"error": "门店不存在"}), 404

        if "file" not in request.files:
            return jsonify({"error": "未找到上传文件 (file)"}), 400

        file = request.files["file"]
        if not file.filename.endswith(".csv"):
            return jsonify({"error": "仅支持 CSV 格式"}), 400

        try:
            df = pd.read_csv(file)
            required = {"sku_code", "sale_date", "quantity"}
            if not required.issubset(df.columns):
                return jsonify({"error": f"CSV 必须包含列: {required}"}), 400

            # 若 CSV 含 store_id 列则保留，否则使用当前门店
            if "store_id" not in df.columns:
                df["store_id"] = store_code

            cleaned = clean_sales_data(df)
            imported = 0
            skipped = 0

            for _, row in cleaned.iterrows():
                row_store_code = str(row.get("store_id", store_code))
                if row_store_code != store_code and g.current_user.role != "admin":
                    skipped += 1
                    continue

                row_store = _get_store_by_code(row_store_code)
                if not row_store:
                    skipped += 1
                    continue

                material = RawMaterial.query.filter_by(sku_code=row["sku_code"]).first()
                if not material:
                    skipped += 1
                    continue

                sale_date = pd.to_datetime(row["sale_date"]).date()
                existing = SalesRecord.query.filter_by(
                    store_id=row_store.id,
                    material_id=material.id,
                    sale_date=sale_date,
                ).first()

                if existing:
                    existing.quantity = float(row["quantity"])
                    existing.is_anomaly = bool(row.get("is_anomaly", False))
                else:
                    db.session.add(
                        SalesRecord(
                            store_id=row_store.id,
                            material_id=material.id,
                            sale_date=sale_date,
                            quantity=float(row["quantity"]),
                            is_anomaly=bool(row.get("is_anomaly", False)),
                            note=row.get("note"),
                        )
                    )
                imported += 1

            db.session.commit()
            return jsonify(
                {
                    "message": "数据上传成功",
                    "store_code": store_code,
                    "imported_rows": imported,
                    "skipped_rows": skipped,
                    "cleaned_preview": cleaned.head(5).to_dict(orient="records"),
                }
            )
        except Exception as exc:
            db.session.rollback()
            return jsonify({"error": str(exc)}), 500

    @app.route("/api/run_model", methods=["POST"])
    @login_required
    def run_model():
        store_code, err = resolve_store_id(g.current_user)
        if err:
            return err

        store = _get_store_by_code(store_code)
        if not store:
            return jsonify({"error": "门店不存在"}), 404

        payload = request.get_json(silent=True) or {}
        horizon_days = int(payload.get("horizon_days", 7))
        service_level = float(payload.get("service_level", 0.95))
        overrides = {m["sku_code"]: m for m in payload.get("materials", []) if "sku_code" in m}

        materials_data = _materials_for_store(store_code)
        if not materials_data:
            return jsonify({"error": "该门店无库存数据，请先运行 seed_data.py"}), 400

        sales_rows = []
        for sr in SalesRecord.query.filter_by(store_id=store.id).all():
            mat = RawMaterial.query.get(sr.material_id)
            sales_rows.append(
                {
                    "material_id": sr.material_id,
                    "sku_code": mat.sku_code if mat else "",
                    "sale_date": sr.sale_date,
                    "quantity": sr.quantity,
                    "is_anomaly": sr.is_anomaly,
                }
            )
        sales_df = pd.DataFrame(sales_rows) if sales_rows else pd.DataFrame(
            columns=["material_id", "sku_code", "sale_date", "quantity", "is_anomaly"]
        )

        contexts = []
        for m in materials_data:
            ov = overrides.get(m["sku_code"], {})
            contexts.append(
                MaterialContext(
                    sku_code=m["sku_code"],
                    name=m["name"],
                    current_stock=float(ov.get("current_stock", m["current_stock"])),
                    in_transit_qty=float(ov.get("in_transit_qty", m["in_transit_qty"])),
                    safety_stock=float(ov.get("safety_stock", m["safety_stock"])),
                    lead_time_days=int(ov.get("lead_time_days", m["supplier_lead_time_days"])),
                    max_warehouse_capacity=float(
                        ov.get("max_warehouse_capacity", m["max_warehouse_capacity"])
                    ),
                    shelf_life_days=int(ov.get("shelf_life_days", m["shelf_life_days"])),
                    unit_cost=m["unit_cost"],
                    is_perishable=m["is_perishable"],
                    service_level=service_level,
                )
            )

        results = run_inventory_model(contexts, sales_df, horizon_days=horizon_days)

        order_records = []
        for r in results:
            material = RawMaterial.query.filter_by(sku_code=r.sku_code).first()
            inv = StoreInventory.query.filter_by(store_id=store.id, material_id=material.id).first()
            if material and inv:
                inv.reorder_point = r.reorder_point
                record = OrderRecord(
                    store_id=store.id,
                    material_id=material.id,
                    order_type="recommendation",
                    order_qty=r.optimal_order_qty,
                    reorder_point=r.reorder_point,
                    optimal_order_qty=r.optimal_order_qty,
                    forecast_demand=r.forecast_weekly_demand,
                    lead_time_days=material.supplier_lead_time_days,
                    reason=r.reasoning,
                    status="draft",
                    created_by=g.current_user.username,
                )
                db.session.add(record)
                order_records.append(record)

        db.session.commit()

        return jsonify(
            {
                "store_code": store_code,
                "horizon_days": horizon_days,
                "results": [
                    {
                        "sku_code": r.sku_code,
                        "name": r.name,
                        "forecast_daily_demand": r.forecast_daily_demand,
                        "forecast_weekly_demand": r.forecast_weekly_demand,
                        "reorder_point": r.reorder_point,
                        "optimal_order_qty": r.optimal_order_qty,
                        "should_order": r.should_order,
                        "available_stock": r.available_stock,
                        "projected_stock_at_delivery": r.projected_stock_at_delivery,
                        "alert_level": r.alert_level,
                        "alert_message": r.alert_message,
                        "reasoning": r.reasoning,
                        "constraints_applied": r.constraints_applied,
                    }
                    for r in results
                ],
                "alerts": [
                    {
                        "sku_code": r.sku_code,
                        "name": r.name,
                        "level": r.alert_level,
                        "message": r.alert_message,
                    }
                    for r in results
                    if r.alert_level in ("warning", "critical")
                ],
                "order_record_ids": [o.id for o in order_records],
            }
        )

    @app.route("/api/generate_report", methods=["POST"])
    @login_required
    def generate_report():
        store_code, err = resolve_store_id(g.current_user)
        if err:
            return err

        store = _get_store_by_code(store_code)
        payload = request.get_json(silent=True) or {}
        results = payload.get("results", [])

        if not results:
            latest = (
                OrderRecord.query.filter_by(store_id=store.id)
                .order_by(OrderRecord.created_at.desc())
                .limit(20)
                .all()
            )
            results = [
                {
                    "sku_code": o.material.sku_code,
                    "name": o.material.name,
                    "optimal_order_qty": o.optimal_order_qty,
                    "reorder_point": o.reorder_point,
                    "forecast_weekly_demand": o.forecast_demand,
                    "reasoning": o.reason,
                }
                for o in latest
            ]

        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4

        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(2 * cm, height - 2 * cm, "ChainCater OptiFlow - Order Analysis Report")
        pdf.setFont("Helvetica", 10)
        pdf.drawString(2 * cm, height - 2.8 * cm, f"Store: {store_code} | {datetime.now():%Y-%m-%d %H:%M}")

        y = height - 4 * cm
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(2 * cm, y, "Recommendations")
        y -= 0.8 * cm

        pdf.setFont("Helvetica", 9)
        for item in results:
            if y < 3 * cm:
                pdf.showPage()
                y = height - 2 * cm
                pdf.setFont("Helvetica", 9)

            line = (
                f"{item.get('sku_code', 'N/A')} | {item.get('name', '')} | "
                f"Order Qty: {item.get('optimal_order_qty', 0)} | "
                f"ROP: {item.get('reorder_point', 0)}"
            )
            pdf.drawString(2 * cm, y, line[:100])
            y -= 0.5 * cm
            reason = item.get("reasoning", "") or ""
            if reason:
                pdf.drawString(2.5 * cm, y, reason[:90])
                y -= 0.6 * cm

        pdf.save()
        buffer.seek(0)

        return send_file(
            buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"optiflow_{store_code}_{datetime.now():%Y%m%d_%H%M}.pdf",
        )


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
