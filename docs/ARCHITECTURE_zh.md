# ChainCater OptiFlow 系统架构文档

## 1. 架构概览

```
┌─────────────────────────────────────────────────────────────┐
│                    浏览器 (React + Ant Design)               │
│  ┌──────────┐ ┌──────────────┐ ┌──────────┐ ┌─────────────┐ │
│  │ 数据看板  │ │ 订货建议      │ │ 库存预警  │ │ 报告生成     │ │
│  └────┬─────┘ └──────┬───────┘ └────┬─────┘ └──────┬──────┘ │
└───────┼──────────────┼──────────────┼──────────────┼────────┘
        │              │              │              │
        └──────────────┴──────────────┴──────────────┘
                              │ HTTP / JSON
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Flask REST API (Python)                    │
│  /api/upload_data  /api/run_model  /api/generate_report      │
│  /api/dashboard    /api/materials  /api/health               │
└────────────────────────────┬────────────────────────────────┘
                             │
        ┌────────────────────┼────────────────────┐
        ▼                    ▼                    ▼
┌───────────────┐   ┌────────────────┐   ┌─────────────────┐
│  model.py     │   │  SQLAlchemy    │   │  ReportLab PDF  │
│  订货算法引擎   │   │  models.py     │   │  报告生成        │
└───────────────┘   └───────┬────────┘   └─────────────────┘
                            ▼
                   ┌─────────────────┐
                   │ SQLite / PG     │
                   └─────────────────┘
```

## 2. 技术栈

| 层级 | 技术 | 说明 |
|------|------|------|
| 前端 | React 18, Ant Design 5, Axios | SPA，开发代理至 Flask |
| 后端 | Flask 3, Flask-CORS, Flask-SQLAlchemy | RESTful API |
| 算法 | Pandas, NumPy | 清洗、预测、ROP/EOQ |
| 报告 | ReportLab | PDF 生成 |
| 数据库 | SQLite（默认）/ PostgreSQL | ORM 抽象 |

## 3. 核心 API 设计

### POST `/api/upload_data`

- **Content-Type**: `multipart/form-data`
- **字段**: `file` (CSV)
- **必需列**: `sku_code`, `sale_date`, `quantity`
- **处理**: 清洗 → 写入 `SalesRecord`

### POST `/api/run_model`

- **Body**:
```json
{
  "horizon_days": 7,
  "service_level": 0.95,
  "materials": [
    {
      "sku_code": "VEG001",
      "lead_time_days": 3,
      "safety_stock": 20,
      "max_warehouse_capacity": 200,
      "in_transit_qty": 10,
      "current_stock": 25
    }
  ]
}
```
- **输出**: 各 SKU 的 ROP、建议订货量、预警、依据说明

### POST `/api/generate_report`

- **Body**: `{ "results": [...] }` 可选；缺省取最近订货记录
- **输出**: PDF 文件流

## 4. 算法架构（model.py）

```
销售数据 → clean_sales_data()
              ↓
         forecast_demand() / forecast_daily_demand()
              ↓
    MaterialContext + 约束参数
              ↓
    calculate_optimal_order_qty()
      • available = stock + in_transit
      • projected = available - lead_time_demand
      • ROP = μ×L + SS
      • order if projected ≤ ROP
      • cap by shelf_life & warehouse
              ↓
         ModelResult[]
```

## 5. 数据库 ER 关系

```
RawMaterial (1) ──< (N) OrderRecord
RawMaterial (1) ──< (N) SalesRecord
```

## 6. 部署拓扑

**开发环境**: 前端 `:3000` + 后端 `:5000`  
**生产建议**: Nginx 反向代理 → Gunicorn (Flask) + 静态 React build

## 7. 安全与扩展

- CORS 可配置为指定域名
- 生产使用环境变量 `DATABASE_URL`, `SECRET_KEY`
- 认证模块（JWT/OAuth）可在 v1.1 接入 Flask 蓝图

## 8. 目录结构

```
backend/
  app.py           # 路由与工厂
  model.py         # 算法
  models.py        # ORM
  seed_data.py     # 测试数据
  data/            # 示例 CSV
frontend/
  src/
    App.js
    components/
      OrderRecommendation.js
    services/api.js
docs/              # 文档
```
