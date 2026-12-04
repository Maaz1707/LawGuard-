FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY . .
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org . \
    && mkdir -p datasets/annotations/uploads
EXPOSE 3001
HEALTHCHECK --interval=30s --timeout=5s --start-period=45s --retries=3 CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:3001/api/v3/health', timeout=4)"
CMD ["uvicorn", "services.api.app:app", "--host", "0.0.0.0", "--port", "3001", "--workers", "1"]
