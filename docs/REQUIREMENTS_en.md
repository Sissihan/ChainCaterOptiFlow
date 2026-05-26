# ChainCater OptiFlow Environment Requirements

## 1. Hardware

| Environment | CPU | RAM | Disk |
|-------------|-----|-----|------|
| Development | 2+ cores | 4 GB+ | 2 GB free |
| Production (SMB) | 4+ cores | 8 GB+ | 20 GB+ SSD |

## 2. Software

### Backend
- Python 3.10–3.12
- Dependencies: see `backend/requirements.txt`

### Frontend
- Node.js 18 LTS or 20 LTS
- npm 9+
- Dependencies: see `frontend/package.json`

## 3. Ports

| Service | Port |
|---------|------|
| Flask API | 5000 |
| React dev | 3000 |

## 4. Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | DB connection | SQLite file |
| `SECRET_KEY` | Flask secret | dev default |
| `REACT_APP_API_URL` | API base URL | `/api` |

## 5. Browsers

Chrome 90+, Edge 90+, Firefox 90+, Safari 14+.

## 6. OS

Windows 10+, macOS 12+, Ubuntu 20.04+.
