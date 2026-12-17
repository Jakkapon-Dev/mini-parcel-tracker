FROM python:3.14-slim

WORKDIR /app
COPY requirements.txt requirements-dev.txt ./
# Trade-off: test deps ship in the image so `docker compose run --rm backend
# python -m pytest` needs nothing installed locally; add a test stage if size matters.
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY app ./app
COPY tests ./tests

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
