# ChainCater OptiFlow 环境要求

## 1. 硬件要求

| 环境 | CPU | 内存 | 磁盘 |
|------|-----|------|------|
| 开发 | 2 核+ | 4 GB+ | 2 GB 可用 |
| 生产（中小规模） | 4 核+ | 8 GB+ | 20 GB+ SSD |

## 2. 软件依赖

### 后端

| 组件 | 版本要求 |
|------|----------|
| Python | 3.10 ~ 3.12 |
| pip | 最新稳定版 |
| 可选 PostgreSQL | 14+ |

Python 包见 `backend/requirements.txt`：

- flask >= 3.0.0
- flask-cors >= 4.0.0
- flask-sqlalchemy >= 3.1.0
- pandas >= 2.1.0
- numpy >= 1.26.0
- reportlab >= 4.0.0

### 前端

| 组件 | 版本要求 |
|------|----------|
| Node.js | 18 LTS 或 20 LTS |
| npm | 9+ |

主要依赖见 `frontend/package.json`：

- react ^18.2.0
- antd ^5.15.0
- axios ^1.6.7

## 3. 网络与端口

| 服务 | 默认端口 |
|------|----------|
| Flask API | 5000 |
| React Dev Server | 3000 |

生产环境需开放 HTTPS（443）及反向代理配置。

## 4. 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | 数据库连接串 | `sqlite:///chaincater_optiflow.db` |
| `SECRET_KEY` | Flask 密钥 | `dev-chaincater-optiflow` |
| `REACT_APP_API_URL` | 前端 API 基址 | `/api`（开发走 proxy） |

## 5. 浏览器支持

- Chrome 90+
- Edge 90+
- Firefox 90+
- Safari 14+

## 6. 操作系统

- Windows 10/11
- macOS 12+
- Ubuntu 20.04+ / 其他主流 Linux 发行版
