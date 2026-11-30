FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY clearfolio ./clearfolio
COPY service_logging.py .
COPY contracts ./contracts
# The workspace client: static files Flask serves at / and /frontend/.
COPY frontend ./frontend

EXPOSE 8000

# Production server, debug off. Flask's dev server and port 5000 are not used.
# Each worker migrates, then atomically seeds first-start data, before serving.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "clearfolio.wsgi:build_app()"]
