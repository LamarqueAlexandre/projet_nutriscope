FROM python:3.12.16-slim

RUN useradd --create-home nutriscope
WORKDIR /app

RUN chown nutriscope:nutriscope /app

COPY docker/front/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=nutriscope:nutriscope src/front/ .

USER nutriscope

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
