FROM python:3.11-slim
ARG KRONOS_GIT_COMMIT=67b630e67f6a18c9e9be918d9b4337c960db1e9a
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/opt/Kronos:/app KRONOS_GIT_COMMIT=\${KRONOS_GIT_COMMIT}
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /opt
RUN git clone https://github.com/shiyu-coder/Kronos.git /opt/Kronos && cd /opt/Kronos && git checkout \${KRONOS_GIT_COMMIT}
WORKDIR /app
COPY services/kronos_api/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY services/kronos_api/ ./
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
