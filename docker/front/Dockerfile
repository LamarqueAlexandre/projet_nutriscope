FROM python:3.12.16-slim
WORKDIR /app

# Les dépendances d'abord, avec leurs versions exactes (étape mise en cache)
COPY docker/front/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/front/ .

# Ne pas exécuter l'application en administrateur
RUN useradd --create-home nutriscope
USER nutriscope

CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]
