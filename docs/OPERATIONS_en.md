# ChainCater OptiFlow Operations Manual

## 1. Dashboard

Open http://localhost:3000 → **Dashboard** tab.

KPIs: inventory turnover, stockout rate, total stock value, material count.

## 2. Data Import

### CSV Schema

Required: `sku_code`, `sale_date`, `quantity`  
Optional: `store_id`, `is_anomaly`, `note`

Sample: `backend/data/sample_sales.csv`

### Steps

1. Go to **Order Recommendation**
2. Click **Upload historical sales CSV**
3. Wait for success message (cleansing applied automatically)

## 3. Generate Recommendations

### Parameters

| Parameter | Description |
|-----------|-------------|
| Materials (SKUs) | SKUs included in the run |
| Horizon days | Forecast window (default 7) |
| Service level | 90/95/99% → safety stock |
| Lead time | Supplier delivery days |
| Safety stock | Buffer quantity |
| On-hand / In-transit | Optional overrides |
| Max warehouse capacity | Upper bound on order qty |

### Run

Click **Generate weekly order recommendation**. Review table: ROP, optimal qty, alerts, reasoning.

**Available stock** = on-hand + in-transit.  
**Order qty > 0** means replenishment is recommended before lead time elapses.

## 4. Inventory Alerts

**Inventory Alerts** tab lists warning/critical items from the latest model run or static thresholds.

## 5. Reports

After running the model, open **Report Generation** → **Export PDF report**.

## 6. Scenarios

- **Perishables**: shelf-life cap reduces over-ordering (e.g. lettuce)
- **In-transit**: included in effective stock to avoid duplicate orders
- **Anomalies**: flagged rows (e.g. typhoon closure) excluded from forecast

## 7. API Example

```bash
curl -X POST http://localhost:5000/api/run_model \
  -H "Content-Type: application/json" \
  -d '{"horizon_days":7,"service_level":0.95,"materials":[{"sku_code":"VEG001","lead_time_days":2,"safety_stock":30}]}'
```

## 8. Support

Documentation in `docs/`; algorithm in `backend/model.py`.
