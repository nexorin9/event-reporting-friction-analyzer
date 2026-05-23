# 不良事件上报摩擦系数分析器
# Python + Node.js 混合镜像

# ============ Build Stage ============
FROM node:20-alpine AS builder

# 安装 Python 依赖
RUN apk add --no-cache python3 py3-pip && \
    python3 -m ensurepip --upgrade || true

WORKDIR /app

# 复制 Python 源码
COPY src/ ./src/
COPY data/ ./data/
COPY tests/ ./tests/
COPY requirements.txt ./
COPY pyproject.toml ./
COPY setup.py ./
COPY MANIFEST.in ./

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制 Node.js CLI 源码
COPY cli/package*.json ./
COPY cli/tsconfig.json ./
COPY cli/src/ ./cli/src/
COPY cli/public/ ./cli/public/

WORKDIR /app/cli
RUN npm install && npm run build

# ============ Runtime Stage ============
FROM python:3.11-slim AS runtime

# 安装 Node.js 和 nginx
RUN apt-get update && apt-get install -y curl && \
    curl -fsSL https://deb.nodesource.com/setup_20.x | bash - && \
    apt-get install -y nodejs && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# 复制 Python 应用
COPY --from=builder /app/src ./src
COPY --from=builder /app/data ./data
COPY --from=builder /app/tests ./tests
COPY --from=builder /app/requirements.txt ./
COPY --from=builder /app/pyproject.toml ./
COPY --from=builder /app/setup.py ./
COPY --from=builder /app/MANIFEST.in ./

# 安装 Python 依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制 Node.js 构建产物
COPY --from=builder /app/cli/dist ./cli/dist
COPY --from=builder /app/cli/public ./cli/public
COPY --from=builder /app/cli/package*.json ./
COPY --from=builder /app/cli/tsconfig.json ./

WORKDIR /app/cli
RUN npm install --omit=dev

# 创建非 root 用户
RUN useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app
USER appuser

# 暴露端口
EXPOSE 3000

# 环境变量
ENV PYTHONUNBUFFERED=1
ENV NODE_ENV=production

# 默认命令
ENTRYPOINT ["python", "../src/main.py"]
CMD ["--help"]