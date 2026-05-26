# ChainCater OptiFlow

连锁餐饮供应链智能订货优化 Web 应用。

## 测试账号

| 用户名 | 密码 | 角色 | 可访问门店 |
|--------|------|------|-----------|
| admin | Admin@123 | 管理员 | 全部 |
| buyer | Buyer@123 | 采购经理 | 全部 |
| store001 | Store@123 | 店长 | STORE001 |
| store002 | Store@123 | 店长 | STORE002 |

## 快速开始

```bash
# 后端
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
python seed_data.py
python app.py

# 前端（新终端）
cd frontend
npm install
npm start
```

- 前端：http://localhost:3000
- 后端 API：http://localhost:5000/api

## 项目结构

```
ChainCaterOptiFlow/
├── backend/          # Flask API + 订货算法
├── frontend/         # React + Ant Design
├── docs/             # 中英文设计/架构/部署/操作文档
└── README.md
```

## 核心 API

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/upload_data` | POST | CSV 销售数据上传 |
| `/api/run_model` | POST | 运行订货优化模型 |
| `/api/generate_report` | POST | 生成 PDF 分析报告 |

详细文档见 [docs/](docs/) 目录。
