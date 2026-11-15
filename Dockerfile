FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY clearfolio ./clearfolio

EXPOSE 8000

# Production server, debug off. Flask's dev server and port 5000 are not used.
# Each worker applies pending migrations (under an advisory lock) before serving.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "clearfolio.wsgi:build_app()"]
