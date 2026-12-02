FROM python:3.12.16-slim

RUN useradd --create-home nutriscope
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pyproject.toml .
COPY --chown=nutriscope:nutriscope src/ src/
RUN pip install --no-cache-dir --no-deps -e .

USER nutriscope

CMD ["uvicorn", "api.factice:app", "--host", "0.0.0.0", "--port", "8000"]
