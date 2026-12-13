FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-hin poppler-utils && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m pulse && mkdir /data && chown pulse /data
COPY migrations migrations
COPY candidates.py api.py db.py extract.py worker.py evidence.py demo.py ./
USER pulse
ENV DATA_DIR=/data PYTHONUNBUFFERED=1
CMD ["python","-m","uvicorn","api:app","--host","0.0.0.0"]
