# ChainCater OptiFlow 安装部署手册

## 1. 获取代码

```bash
git clone <repository-url> ChainCaterOptiFlow
cd ChainCaterOptiFlow
```

## 2. 后端安装

### 2.1 创建虚拟环境（推荐）

**Windows (PowerShell):**
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2.2 初始化数据库与测试数据

```bash
python seed_data.py
```

输出示例：`Seeded 6 materials and 60 days of sales records.`

### 2.3 启动后端

```bash
python app.py
```

验证：浏览器访问 http://localhost:5000/api/health ，应返回 `{"status":"ok",...}`

## 3. 前端安装

```bash
cd frontend
npm install
npm start
```

浏览器自动打开 http://localhost:3000

> 开发模式下 `package.json` 的 `proxy` 将 `/api` 请求转发至 Flask `:5000`。

## 4. 生产部署

### 4.1 后端（Gunicorn）

```bash
cd backend
pip install gunicorn
export DATABASE_URL="postgresql://user:pass@localhost/optiflow"
export SECRET_KEY="your-production-secret"
gunicorn -w 4 -b 0.0.0.0:5000 "app:app"
```

### 4.2 前端构建

```bash
cd frontend
export REACT_APP_API_URL="https://your-domain.com/api"
npm run build
```

将 `frontend/build/` 静态文件交由 Nginx 托管。

### 4.3 Nginx 示例配置

```nginx
server {
    listen 80;
    server_name optiflow.example.com;

    location / {
        root /var/www/chaincater-optiflow/build;
        try_files $uri /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:5000/api/;
        proxy_set_header Host $host;
        client_max_body_size 20M;
    }
}
```

## 5. Docker 部署（可选）

项目根目录可扩展 `docker-compose.yml`：

```yaml
services:
  backend:
    build: ./backend
    ports: ["5000:5000"]
    environment:
      DATABASE_URL: sqlite:////data/optiflow.db
    volumes: ["./data:/data"]
  frontend:
    build: ./frontend
    ports: ["80:80"]
    depends_on: [backend]
```

## 6. 常见问题

| 问题 | 解决方案 |
|------|----------|
| `run_model` 返回无原材料 | 先执行 `python seed_data.py` |
| 前端无法连接 API | 确认 Flask 已启动；检查 proxy 或 `REACT_APP_API_URL` |
| CSV 上传失败 | 确认含 `sku_code,sale_date,quantity` 且 SKU 已存在于数据库 |
| PDF 中文乱码 | 生产环境可替换 ReportLab 字体为支持中文的 TTF |

## 7. 验证清单

- [ ] `/api/health` 返回 200
- [ ] `/api/materials` 返回 6 条测试原材料
- [ ] 上传 `backend/data/sample_sales.csv` 成功
- [ ] 「生成本周订货建议」返回结果表
- [ ] PDF 报告可下载
