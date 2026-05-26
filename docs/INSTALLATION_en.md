# ChainCater OptiFlow Installation Guide

## 1. Clone Repository

```bash
git clone <repository-url> ChainCaterOptiFlow
cd ChainCaterOptiFlow
```

## 2. Backend Setup

```bash
cd backend
python -m venv venv
# Windows: .\venv\Scripts\Activate.ps1
# Unix: source venv/bin/activate
pip install -r requirements.txt
python seed_data.py
python app.py
```

Verify: http://localhost:5000/api/health

## 3. Frontend Setup

```bash
cd frontend
npm install
npm start
```

Open http://localhost:3000

## 4. Production

### Backend (Gunicorn)

```bash
pip install gunicorn
export DATABASE_URL="postgresql://user:pass@localhost/optiflow"
gunicorn -w 4 -b 0.0.0.0:5000 "app:app"
```

### Frontend Build

```bash
cd frontend
REACT_APP_API_URL="https://your-domain.com/api" npm run build
```

Serve `frontend/build/` via Nginx; proxy `/api/` to Gunicorn.

## 5. Troubleshooting

| Issue | Fix |
|-------|-----|
| No materials on run_model | Run `seed_data.py` |
| Frontend API errors | Start Flask; check proxy / `REACT_APP_API_URL` |
| CSV upload fails | Required columns; SKU must exist in DB |

## 6. Verification Checklist

- [ ] Health endpoint OK
- [ ] Materials list returns seed data
- [ ] CSV upload works
- [ ] Model run returns recommendations
- [ ] PDF download works
