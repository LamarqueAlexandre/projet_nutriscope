FROM python:3.12-slim
WORKDIR /app

COPY pyproject.toml .
COPY src/ src/
RUN pip install --no-cache-dir -e .

RUN useradd --create-home nutriscope
USER nutriscope

CMD ["uvicorn", "api.factice:app", "--host", "0.0.0.0", "--port", "8000"]
