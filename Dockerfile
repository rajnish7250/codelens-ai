FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data && chown 10001 /data
COPY backend backend
COPY frontend frontend
COPY sample sample
USER 10001
ENV DB_PATH=/data/index.db
CMD ["python","-m","uvicorn","backend.main:app","--host","0.0.0.0","--no-access-log"]
