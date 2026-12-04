FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY ml ./ml
COPY services ./services
COPY scripts ./scripts
RUN pip install --no-cache-dir .
ENTRYPOINT ["python"]
CMD ["ml/training/train_transformer.py", "--help"]

