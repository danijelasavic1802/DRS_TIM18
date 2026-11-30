# Engine (Flask) - po uzoru na Dockerfile sa vezbi (pipenv), uz python:3.9-slim
# jer za njega postoje gotovi paketi za sve biblioteke (mysql-connector, reportlab, pillow).
FROM python:3.9-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Vremenska zona (TZ=Europe/Belgrade iz docker-compose) - npr. za vreme u PDF izvestaju
RUN apt-get update && apt-get install -y --no-install-recommends tzdata && rm -rf /var/lib/apt/lists/*

# Biblioteke iz Pipfile.lock (instaliraju se u sistemski Python kontejnera)
RUN pip install pipenv
COPY Pipfile Pipfile.lock ./
RUN pipenv install --system --deploy

# Izvorni kod
COPY . .

ENV UPLOAD_FOLDER=/app/uploads \
    FLASK_DEBUG=0
RUN mkdir -p /app/uploads

EXPOSE 5000

# Produkcijski server sa vise procesa (vidi gunicorn.conf.py)
CMD ["gunicorn", "-c", "gunicorn.conf.py", "wsgi:app"]
