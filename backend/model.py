"""
ChainCater OptiFlow - 订货优化核心算法

参考连锁餐饮企业原材料订货模型研究思路，实现：
  1. 数据清洗（异常值剔除、缺失值填补）
  2. 需求预测（移动平均 + 季节/节假日因子）
  3. 最优订货量与再订货点（含在途货物、交期、仓库容量约束）
  4. 库存预警
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# 节假日与季节因子（可扩展为配置文件）
# ---------------------------------------------------------------------------
HOLIDAY_MULTIPLIERS = {
    "spring_festival": 1.35,
    "national_day": 1.25,
    "mid_autumn": 1.15,
    "weekend": 1.08,
    "default": 1.0,
}

SEASON_MULTIPLIERS = {
    "spring": 1.0,
    "summer": 1.12,  # 冷饮/轻食需求上升
    "autumn": 1.05,
    "winter": 1.18,  # 热食需求上升
}


@dataclass
class MaterialContext:
    """单种原材料的建模上下文。"""

    sku_code: str
    name: str
    current_stock: float
    in_transit_qty: float
    safety_stock: float
    lead_time_days: int
    max_warehouse_capacity: float
    shelf_life_days: int
    unit_cost: float
    is_perishable: bool = True
    service_level: float = 0.95


@dataclass
class ModelResult:
    """模型输出结果。"""

    sku_code: str
    name: str
    forecast_daily_demand: float
    forecast_weekly_demand: float
    reorder_point: float
    optimal_order_qty: float
    should_order: bool
    available_stock: float
    projected_stock_at_delivery: float
    alert_level: str  # normal | warning | critical
    alert_message: str
    reasoning: str
    constraints_applied: dict = field(default_factory=dict)


# ---------------------------------------------------------------------------
# 1. 数据清洗
# ---------------------------------------------------------------------------
def clean_sales_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    清洗历史销售/消耗数据。

    步骤：
      a. 剔除标记为异常的记录（如台风闭店、设备故障）
      b. 用 IQR 方法检测数量异常值并剔除
      c. 按 (material_id, sale_date) 聚合后，用线性插值填补缺失日期
    """
    work = df.copy()
    work["sale_date"] = pd.to_datetime(work["sale_date"])

    if "is_anomaly" in work.columns:
        work = work[~work["is_anomaly"].fillna(False)]

    # IQR 异常值检测（按 material_id 分组）
    def _remove_outliers(group: pd.DataFrame) -> pd.DataFrame:
        q1 = group["quantity"].quantile(0.25)
        q3 = group["quantity"].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        return group[(group["quantity"] >= lower) & (group["quantity"] <= upper)]

    if "material_id" in work.columns:
        work = work.groupby("material_id", group_keys=False).apply(_remove_outliers)
    else:
        work = _remove_outliers(work)

    # 填补缺失日期（线性插值）
    group_col = "material_id" if "material_id" in work.columns else "sku_code"
    filled_frames = []
    for key, group in work.groupby(group_col):
        group = group.sort_values("sale_date").set_index("sale_date")
        full_range = pd.date_range(group.index.min(), group.index.max(), freq="D")
        group = group.reindex(full_range)
        group["quantity"] = group["quantity"].interpolate(method="linear")
        if group_col == "material_id":
            group["material_id"] = key
        else:
            group["sku_code"] = key
        group = group.reset_index(names="sale_date")
        filled_frames.append(group)

    return pd.concat(filled_frames, ignore_index=True) if filled_frames else work


# ---------------------------------------------------------------------------
# 2. 需求预测
# ---------------------------------------------------------------------------
def _season_factor(d: date) -> float:
    month = d.month
    if month in (3, 4, 5):
        return SEASON_MULTIPLIERS["spring"]
    if month in (6, 7, 8):
        return SEASON_MULTIPLIERS["summer"]
    if month in (9, 10, 11):
        return SEASON_MULTIPLIERS["autumn"]
    return SEASON_MULTIPLIERS["winter"]


def _holiday_factor(d: date) -> float:
    # 简化：周末加成；生产环境可对接节假日 API
    if d.weekday() >= 5:
        return HOLIDAY_MULTIPLIERS["weekend"]
    return HOLIDAY_MULTIPLIERS["default"]


def forecast_demand(
    sales_series: pd.Series,
    horizon_days: int = 7,
    base_date: date | None = None,
) -> float:
    """
    预测未来 horizon_days 的总需求量。

    算法：
      1. 计算最近 28 天加权移动平均作为基线日需求
      2. 对未来每一天应用季节因子 × 节假日因子
      3. 累加得到总预测需求
    """
    if sales_series.empty:
        return 0.0

    base_date = base_date or date.today()
    recent = sales_series.tail(28)
    baseline_daily = recent.mean() if len(recent) > 0 else sales_series.mean()

    total = 0.0
    for i in range(horizon_days):
        d = base_date + timedelta(days=i)
        total += baseline_daily * _season_factor(d) * _holiday_factor(d)

    return round(total, 2)


def forecast_daily_demand(sales_series: pd.Series) -> float:
    """返回调整后的日均预测需求（含季节因子）。"""
    if sales_series.empty:
        return 0.0
    baseline = sales_series.tail(28).mean()
    return round(baseline * _season_factor(date.today()), 2)


# ---------------------------------------------------------------------------
# 3. 最优订货点与订货量（核心）
# ---------------------------------------------------------------------------
def calculate_reorder_point(
    daily_demand: float,
    lead_time_days: int,
    safety_stock: float,
    demand_std: float = 0.0,
    service_level: float = 0.95,
) -> float:
    """
    再订货点 (Reorder Point, ROP) 计算：

        ROP = 提前期需求 + 安全库存
            = μ_d × L + SS

    若提供需求标准差，则使用正态分布安全库存：
        SS = z × σ_d × √L

    其中：
        μ_d  = 日均需求
        L    = 供应商交货周期（天）
        z    = 对应服务水平的标准正态分位数
    """
    z_scores = {0.90: 1.28, 0.95: 1.65, 0.99: 2.33}
    z = z_scores.get(service_level, 1.65)

    if demand_std > 0:
        dynamic_safety = z * demand_std * math.sqrt(lead_time_days)
        effective_safety = max(safety_stock, dynamic_safety)
    else:
        effective_safety = safety_stock

    lead_time_demand = daily_demand * lead_time_days
    return round(lead_time_demand + effective_safety, 2)


def calculate_optimal_order_qty(
    ctx: MaterialContext,
    forecast_weekly: float,
    daily_demand: float,
    demand_std: float = 0.0,
) -> ModelResult:
    """
    最优订货量计算（含在途货物与仓库容量约束）。

    伪代码逻辑：
    ─────────────────────────────────────────────────────────
    INPUT:
        current_stock      当前库存
        in_transit_qty     在途数量（已下单未到货）
        safety_stock       安全库存
        lead_time_days     供应商交期
        max_capacity       仓库最大容量
        forecast_weekly    未来一周预测需求
        daily_demand       日均需求

    STEP 1 - 有效可用库存：
        available = current_stock + in_transit_qty

    STEP 2 - 交货周期内预计消耗：
        consumption_during_lead = daily_demand × lead_time_days

    STEP 3 - 预计到货时库存（未补货情景）：
        projected_at_delivery = available - consumption_during_lead

    STEP 4 - 再订货点：
        ROP = daily_demand × lead_time_days + safety_stock

    STEP 5 - 判断是否需要订货：
        IF projected_at_delivery <= ROP:
            should_order = TRUE
        ELSE:
            should_order = FALSE

    STEP 6 - 经济订货量 EOQ 简化版（周期补货）：
        target_stock = forecast_weekly + safety_stock
        raw_order_qty = target_stock - projected_at_delivery

    STEP 7 - 易腐品保质期约束：
        IF is_perishable:
            max_by_shelf = daily_demand × shelf_life_days × 0.85
            raw_order_qty = MIN(raw_order_qty, max_by_shelf)

    STEP 8 - 仓库容量约束：
        max_allowed = max_capacity - projected_at_delivery
        optimal_qty = CLAMP(raw_order_qty, 0, max_allowed)

    STEP 9 - 库存预警：
        IF available <= safety_stock × 0.5  → critical
        ELIF available <= safety_stock      → warning
        ELSE                                  → normal
    ─────────────────────────────────────────────────────────
    """
    available = ctx.current_stock + ctx.in_transit_qty
    consumption_during_lead = daily_demand * ctx.lead_time_days
    projected_at_delivery = available - consumption_during_lead

    rop = calculate_reorder_point(
        daily_demand=daily_demand,
        lead_time_days=ctx.lead_time_days,
        safety_stock=ctx.safety_stock,
        demand_std=demand_std,
        service_level=ctx.service_level,
    )

    should_order = projected_at_delivery <= rop

    # 目标：覆盖未来一周 + 维持安全库存
    target_stock = forecast_weekly + ctx.safety_stock
    raw_order_qty = max(0.0, target_stock - projected_at_delivery)

    constraints: dict[str, Any] = {}

    # 易腐品：不超过保质期可消耗量（留 15% 缓冲防浪费）
    if ctx.is_perishable:
        max_by_shelf = daily_demand * ctx.shelf_life_days * 0.85
        if raw_order_qty > max_by_shelf:
            constraints["shelf_life_cap"] = round(max_by_shelf, 2)
            raw_order_qty = max_by_shelf

    # 仓库容量
    max_allowed = max(0.0, ctx.max_warehouse_capacity - max(projected_at_delivery, 0))
    if raw_order_qty > max_allowed:
        constraints["warehouse_cap"] = round(max_allowed, 2)
        raw_order_qty = max_allowed

    optimal_qty = round(raw_order_qty, 2) if should_order else 0.0

    # 预警等级
    if available <= ctx.safety_stock * 0.5:
        alert_level = "critical"
        alert_message = f"库存严重不足：可用 {available}{ctx.name}，低于安全库存 50%"
    elif available <= ctx.safety_stock:
        alert_level = "warning"
        alert_message = f"库存预警：可用 {available}，已低于安全库存 {ctx.safety_stock}"
    elif projected_at_delivery <= rop:
        alert_level = "warning"
        alert_message = f"预计交期到达时库存将触达再订货点"
    else:
        alert_level = "normal"
        alert_message = "库存水平正常"

    reasoning_parts = [
        f"当前库存 {ctx.current_stock}，在途 {ctx.in_transit_qty}，有效可用 {available}",
        f"日均预测需求 {daily_demand}，交期 {ctx.lead_time_days} 天",
        f"预计到货时库存 {round(projected_at_delivery, 2)}，再订货点 {rop}",
    ]
    if should_order:
        reasoning_parts.append(f"建议订货 {optimal_qty}（目标覆盖未来一周需求 {forecast_weekly}）")
    else:
        reasoning_parts.append("当前无需补货")

    return ModelResult(
        sku_code=ctx.sku_code,
        name=ctx.name,
        forecast_daily_demand=daily_demand,
        forecast_weekly_demand=forecast_weekly,
        reorder_point=rop,
        optimal_order_qty=optimal_qty,
        should_order=should_order,
        available_stock=available,
        projected_stock_at_delivery=round(projected_at_delivery, 2),
        alert_level=alert_level,
        alert_message=alert_message,
        reasoning="；".join(reasoning_parts),
        constraints_applied=constraints,
    )


def run_inventory_model(
    materials: list[MaterialContext],
    sales_df: pd.DataFrame,
    horizon_days: int = 7,
) -> list[ModelResult]:
    """批量运行订货模型。"""
    cleaned = clean_sales_data(sales_df)
    results: list[ModelResult] = []

    for ctx in materials:
        mat_sales = cleaned[cleaned["sku_code"] == ctx.sku_code] if "sku_code" in cleaned.columns else cleaned
        if "material_id" in cleaned.columns and mat_sales.empty:
            mat_sales = cleaned  # fallback

        series = mat_sales.sort_values("sale_date")["quantity"] if not mat_sales.empty else pd.Series(dtype=float)
        daily = forecast_daily_demand(series)
        weekly = forecast_demand(series, horizon_days=horizon_days)
        std = series.tail(28).std() if len(series) >= 7 else 0.0

        result = calculate_optimal_order_qty(ctx, weekly, daily, demand_std=std or 0.0)
        results.append(result)

    return results


def get_inventory_alerts(results: list[ModelResult]) -> list[dict]:
    """从模型结果中提取库存预警列表。"""
    alerts = []
    for r in results:
        if r.alert_level in ("warning", "critical"):
            alerts.append(
                {
                    "sku_code": r.sku_code,
                    "name": r.name,
                    "level": r.alert_level,
                    "message": r.alert_message,
                    "available_stock": r.available_stock,
                    "reorder_point": r.reorder_point,
                }
            )
    return alerts
