FROM python:3.11-slim

RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip --no-cache-dir install -r requirements.txt
EXPOSE 8000
ENV DATABASE_URL sqlite:///database.db

COPY backend.py .
CMD fastapi run backend.py --host 0.0.0.0 --port 8000