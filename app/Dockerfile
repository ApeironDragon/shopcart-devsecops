# Stage 1: install the dependencies
FROM python:3.12-slim AS build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# Stage 2: only the runtime, the packages and our code
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=build /install /usr/local
COPY app.py observability.py frontend.py ./
COPY static ./static
USER 10001
EXPOSE 5000
CMD ["gunicorn", "--preload", "-w", "1", "--threads", "4", "-b", "0.0.0.0:5000", "app:app"]
