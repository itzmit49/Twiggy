FROM python:3.13-slim
WORKDIR /srv
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY scripts scripts
COPY data data
COPY alembic.ini .
CMD ["sh","-c","python -m alembic upgrade head && python -m scripts.seed && exec uvicorn backend.app.main:app --host 0.0.0.0 --port 8000"]
