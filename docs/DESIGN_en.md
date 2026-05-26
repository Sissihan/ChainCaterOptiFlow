# ChainCater OptiFlow Design Document

## 1. Background

Chain restaurants face significant challenges in raw material ordering, inventory management, and supply chain responsiveness:

- **Demand volatility** from holidays, promotions, and seasonal shifts
- **Perishable waste** for vegetables and meats with short shelf lives
- **Lead time and capacity constraints** from suppliers and warehouses
- **In-transit blind spots** when decisions ignore goods already ordered

ChainCater OptiFlow applies research methodology from the *Chain Restaurant Raw Material Ordering Model* to deliver an integrated web application for data cleansing, demand forecasting, constrained optimization, and decision support.

## 2. Product Goals

| Goal | Metric |
|------|--------|
| Lower inventory cost | Higher turnover, less overstock |
| Reduce stockouts | Lower stockout rate |
| Reduce waste | Shelf-life caps for perishables |
| Faster decisions | One-click purchase recommendations + PDF reports |

## 3. Target Users

- **Procurement managers** — weekly/monthly ordering plans
- **Warehouse administrators** — stock levels and in-transit monitoring
- **Store managers** — alerts and recommendations (multi-store extensible)

## 4. Functional Modules

### 4.1 Data Cube
CSV/POS ingestion, anomaly removal (IQR + flagged events), missing-date interpolation.

### 4.2 Demand Radar
28-day moving average baseline with seasonal and holiday multipliers; 7-day forecast horizon.

### 4.3 Order Brain
Reorder point and optimal order quantity under lead time, safety stock, warehouse capacity, and in-transit constraints.

### 4.4 Supply Chain View
Effective stock = on-hand + in-transit; warning/critical alerts below safety thresholds.

### 4.5 Decision Sandbox
Reasoning text per SKU, PDF export; future cost simulation across strategies.

## 5. User Flow

Dashboard KPIs → Data import → Parameter setup → Generate recommendations → Export PDF.

## 6. UI Design

Four tabs: Dashboard, Order Recommendation, Inventory Alerts, Report Generation.  
Stack: React 18 + Ant Design 5.

## 7. Data Model

`RawMaterial`, `OrderRecord`, `SalesRecord` — see `backend/models.py`.

## 8. Non-Functional Requirements

SQLite for dev; PostgreSQL for production; batch model < 5s for ~100 SKUs; bilingual documentation.

## 9. Roadmap

- **v1.0** — Core APIs, four tabs, baseline algorithm
- **v1.1** — Multi-store, promotion events
- **v2.0** — Supplier integration, live POS sync
