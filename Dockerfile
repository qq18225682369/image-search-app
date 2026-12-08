FROM python:3.12-slim

WORKDIR /app

# 系统依赖
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

# Python 依赖
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# 代码
COPY backend backend
COPY scripts scripts
COPY serve.py .

# 前端构建产物（由 CI 构建后 COPY，或本地构建后传入）
# 在 Render 上用 buildCommand 构建前端，因此此处只保留目录占位
RUN mkdir -p frontend

ENV PORT=8000
EXPOSE 8000

CMD ["python", "serve.py"]
