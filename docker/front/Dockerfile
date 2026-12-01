FROM python:3.12-slim
WORKDIR /app

RUN pip install --no-cache-dir streamlit requests
COPY src/front/ .

RUN useradd --create-home nutriscope
USER nutriscope

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
