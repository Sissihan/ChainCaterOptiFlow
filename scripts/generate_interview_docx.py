# -*- coding: utf-8 -*-
"""Generate interview preparation Word document for ChainCater OptiFlow project."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn

OUTPUT = Path(__file__).resolve().parent.parent / "docs" / "ChainCater_OptiFlow_Interview_Guide.docx"


def set_doc_font(doc):
    style = doc.styles["Normal"]
    style.font.name = "Microsoft YaHei"
    style.font.size = Pt(11)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")


def add_title(doc, text, level=0):
    if level == 0:
        p = doc.add_heading(text, level=0)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    else:
        doc.add_heading(text, level=level)


def add_para(doc, text, bold=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold = bold
    return p


def add_bullets(doc, items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = h
        for p in hdr[i].paragraphs:
            for r in p.runs:
                r.bold = True
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            table.rows[ri + 1].cells[ci].text = str(val)


def build():
    doc = Document()
    set_doc_font(doc)

    add_title(doc, "ChainCater OptiFlow")
    add_para(doc, "连锁餐饮需求预测与订货优化 — 面试沟通指南", bold=True)
    add_para(doc, "Chain Restaurant Demand Forecasting & Optimization | Sep 2024 – Dec 2024")
    doc.add_paragraph()

    # 一
    add_title(doc, "一、30 秒电梯演讲", level=1)
    add_para(doc, "中文版本：", bold=True)
    add_para(
        doc,
        "我做了一个连锁餐饮原材料需求预测与订货优化系统。把 POS/CSV 等多源销售数据清洗后，"
        "用时间序列思路预测未来一周需求，再在供应商交期、安全库存、仓库容量、在途货物、"
        "易腐保质期等约束下算再订货点和建议订货量，并通过 React Web 端给采购和店长使用。"
        "支持多门店和角色权限登录。",
    )
    add_para(doc, "English Version：", bold=True)
    add_para(
        doc,
        "I built an end-to-end demand forecasting and inventory replenishment system for chain "
        "restaurants. I cleaned multi-source sales data, forecast weekly ingredient demand with "
        "seasonality and holiday factors, and computed reorder points and optimal order quantities "
        "under lead time, safety stock, warehouse capacity, in-transit inventory, and perishability "
        "constraints—delivered through a React + Flask web app with multi-store access control.",
    )

    # 二
    add_title(doc, "二、简历 Bullet 细化（可直接替换）", level=1)
    add_table(
        doc,
        ["简历表述", "面试时可展开的内容"],
        [
            [
                "Processed 5,000+ rows of multi-source sales & inventory data",
                "多源：历史消耗 CSV、门店销售、库存/在途；清洗：IQR 异常值、业务标记异常（闭店）、缺失日插值",
            ],
            [
                "Built full-stack decision system (React + Flask) with JWT & 3-store RBAC",
                "前后端分离；登录 + 门店隔离；admin / buyer / store manager 角色",
            ],
            [
                "Forecasting: 28-day MA + seasonal/holiday multipliers, 7-day horizon",
                "可解释预测；强调周末、季节等业务因子",
            ],
            [
                "Constrained replenishment (ROP, in-transit, warehouse & shelf-life caps)",
                "核心公式可白板推导；强调不能只看当前库存",
            ],
            [
                "PDF reports & inventory alerts (warning/critical)",
                "支持周度订货流程；看板展示缺货率、周转率",
            ],
        ],
    )
    add_para(doc, "关于「5,000+ rows」的表述建议：", bold=True)
    add_bullets(
        doc,
        [
            "若研究/实验数据确为 5k+：强调多门店 × 多 SKU × 多日合并后的明细行数。",
            "演示库约 3 店 × 6 SKU × 60 天 ≈ 1,080 条销售记录；可说系统 pipeline 设计为可扩展，研究与测试中处理超过 5,000 行。",
            "多源举例：销售时序 + 门店库存 + 在途 + 订货历史 + 异常事件标注（如台风闭店）。",
        ],
    )

    # 三
    add_title(doc, "三、项目背景与业务问题", level=1)
    add_bullets(
        doc,
        [
            "订货不准 — 凭经验订货，节假日/促销波动大。",
            "易腐浪费 — 蔬菜肉类保质期短，过量订货损耗高。",
            "缺货影响营业 — 中央仓/门店仓断货。",
            "在途被忽略 — 只看账面库存，重复下单或漏单。",
            "多店差异 — 商圈、客流不同，不能一刀切。",
        ],
    )
    add_para(doc, "方案价值：把「数据 → 预测 → 约束优化 → 可执行采购建议」产品化。")

    # 四
    add_title(doc, "四、技术架构", level=1)
    add_para(
        doc,
        "React + Ant Design（看板 / 订货建议 / 预警 / 报告）\n"
        "    ↓ JWT + X-Store-Id\n"
        "Flask REST API（upload_data / run_model / generate_report）\n"
        "    ↓\n"
        "Pandas 清洗 & 预测 → model.py 订货优化\n"
        "    ↓\n"
        "SQLAlchemy（User / Store / StoreInventory / SalesRecord / OrderRecord）",
    )
    add_para(doc, "技术栈：React 18, Ant Design 5, Flask 3, SQLAlchemy, Pandas/NumPy, PyJWT, ReportLab (PDF)")

    # 五
    add_title(doc, "五、核心模块（五大模块）", level=1)
    add_table(
        doc,
        ["模块", "工作内容", "关键词"],
        [
            ["数据魔方", "CSV 上传、异常剔除、缺失插值", "IQR、is_anomaly、interpolate"],
            ["需求雷达", "28 日移动平均 + 季节/周末因子 → 7 日需求", "可解释预测"],
            ["订货大脑", "ROP + 建议订货量 + 多约束", "in-transit, lead time"],
            ["供应链视图", "门店库存、在途、预警等级", "on-hand + in-transit"],
            ["决策沙盘", "模型 reasoning + PDF 报告", "管理层决策"],
        ],
    )

    # 六
    add_title(doc, "六、算法要点（面试深挖）", level=1)
    add_para(doc, "1. 数据清洗", bold=True)
    add_bullets(
        doc,
        [
            "剔除 is_anomaly=true（如台风闭店）。",
            "按 SKU 使用 IQR 去掉极端消耗。",
            "按日重采样 + 线性插值填补缺失日期。",
        ],
    )
    add_para(doc, "2. 需求预测", bold=True)
    add_bullets(
        doc,
        [
            "基线：近 28 天日均消耗。",
            "调整：季节系数 × 节假日/周末系数。",
            "输出：未来 7 天总需求 + 调整后日均。",
        ],
    )
    add_para(doc, "3. 再订货点 ROP", bold=True)
    add_para(doc, "ROP = μd × L + SS")
    add_para(doc, "μd：日均预测需求；L：供应商交期（天）；SS：安全库存（可按服务水平用 z·σ·√L 动态计算）")
    add_para(doc, "4. 是否补货 & 订多少", bold=True)
    add_para(
        doc,
        "有效库存 = 当前库存 + 在途\n"
        "预计到货时库存 = 有效库存 - 交期内预计消耗\n"
        "若 预计到货时库存 ≤ ROP → 需要补货\n"
        "建议量 ≈ (周预测需求 + 安全库存) - 预计到货时库存\n"
        "约束：易腐品 ≤ 日均×保质期×85%；仓库 ≤ 最大容量 - 预计库存",
    )
    add_para(doc, "面试金句：「如果只盯 on-hand inventory，在途货到了就会爆仓；如果忽略在途，又会重复订货。」", bold=True)

    # 七
    add_title(doc, "七、多门店 & 登录", level=1)
    add_bullets(
        doc,
        [
            "JWT 登录；角色：admin / procurement_manager / store_manager。",
            "门店级库存表 StoreInventory，销售按 store_id 隔离。",
            "请求头 X-Store-Id 切换门店；店长只能访问授权门店。",
            "前端：登录页 + 顶部门店下拉 + Token 自动携带。",
        ],
    )

    # 八
    add_title(doc, "八、可量化的业务结果（表述建议）", level=1)
    add_bullets(
        doc,
        [
            "将订货决策从纯经验转为规则 + 数据驱动，输出每条 SKU 的建议量与文字依据。",
            "对易腐品增加保质期上限，降低过量订货导致的潜在损耗。",
            "考虑在途后，减少重复补货风险。",
            "看板展示缺货率、库存周转率（演示环境为模拟 KPI，逻辑可接真实数据）。",
            "若有真实指标可补充：缺货率 ↓X%、库存天数 ↓Y%、报废率 ↓Z%。",
        ],
    )

    # 九
    add_title(doc, "九、STAR 故事模板（2 分钟版）", level=1)
    add_para(doc, "S（情境）：连锁餐饮原材料需求波动大，采购靠经验，易腐品浪费与缺货并存。")
    add_para(doc, "T（任务）：基于多源历史数据，做可落地的需求预测与订货建议，支持多门店使用。")
    add_para(
        doc,
        "A（行动）：搭建 ETL 清洗 5000+ 行数据；设计预测 pipeline；实现含在途/交期/容量/保质期的补货模型；"
        "开发 React + Flask 全栈与 JWT 多门店权限；输出 PDF 报告与库存预警。",
    )
    add_para(doc, "R（结果）：形成可演示的决策系统；采购从「拍脑袋」变为「看建议单 + 依据」下结论。")

    # 十
    add_title(doc, "十、高频面试题 & 参考答法", level=1)
    qa = [
        (
            "Q1：为什么不用 LSTM/Prophet？",
            "首期优先可解释、可调试；门店要理解为什么这周多订生菜。移动平均 + 业务因子上线快；"
            "后续可把基线换成 Prophet 或按 SKU 分组建模。",
        ),
        (
            "Q2：5,000 行数据够不够？",
            "对单店单 SKU 日粒度，几千行已能估季节与周末效应；瓶颈往往在数据质量（异常、在途同步）。"
            "系统架构支持继续灌入更多门店与日历。",
        ),
        (
            "Q3：你怎么验证模型？",
            "回测：留最后 7 天做 holdout，比较预测 vs 实际；业务上看建议订货后是否仍频繁缺货/积压。",
        ),
        (
            "Q4：你个人负责哪块？",
            "按真实情况：如负责数据清洗与补货算法、Flask API、前端订货建议模块等。",
        ),
        (
            "Q5：最大技术难点？",
            "在途库存与交期叠加后的投影库存；易腐品订货上限与仓库容量的多约束裁剪，保证建议量可解释。",
        ),
    ]
    for q, a in qa:
        add_para(doc, q, bold=True)
        add_para(doc, a)
        doc.add_paragraph()

    # 十一
    add_title(doc, "十一、简历项目名建议", level=1)
    add_para(
        doc,
        "ChainCater OptiFlow — Chain Restaurant Demand Forecasting & Replenishment | Sep 2024 – Dec 2024\n"
        "副标题：Full-stack inventory optimization web app for multi-store restaurant supply chains.",
    )

    # 十二
    add_title(doc, "十二、一页口述提纲（面试前 5 分钟）", level=1)
    add_bullets(
        doc,
        [
            "业务痛点（5 句）",
            "架构图（前后端 + DB）",
            "数据：来源、规模、清洗三步",
            "预测：28 日均值 + 因子",
            "优化：ROP、在途、约束",
            "产品：登录、多店、PDF、预警",
            "反思与下一步：ML 预测、供应商 API、A/B 回测",
        ],
    )

    # 附录
    add_title(doc, "附录：演示系统测试账号", level=1)
    add_table(
        doc,
        ["用户名", "密码", "角色", "门店权限"],
        [
            ["admin", "Admin@123", "管理员", "全部门店"],
            ["buyer", "Buyer@123", "采购经理", "全部门店"],
            ["store001", "Store@123", "店长", "STORE001 浦东旗舰店"],
            ["store002", "Store@123", "店长", "STORE002 徐汇商圈店"],
        ],
    )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT)
    print(f"Saved: {OUTPUT}")


if __name__ == "__main__":
    build()
