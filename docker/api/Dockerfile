FROM python:3.12.16-slim
WORKDIR /app

# Les dépendances d'abord, avec leurs versions exactes : tant que requirements.txt
# ne change pas, Docker réutilise cette étape depuis son cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Puis le projet seul (--no-deps : ses dépendances sont déjà installées).
# -e laisse le code dans /app/src : config.py y calcule la racine du projet
COPY pyproject.toml .
COPY src/ src/
RUN pip install --no-cache-dir --no-deps -e .

# Ne pas exécuter l'application en administrateur
RUN useradd --create-home nutriscope
USER nutriscope

CMD ["uvicorn", "api.factice:app", "--host", "0.0.0.0", "--port", "8000"]
