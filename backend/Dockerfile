FROM docker.1ms.run/library/python:3.12-slim

# 设置中科大 PyPI 镜像源
ENV PIP_INDEX_URL=https://pypi.mirrors.ustc.edu.cn/simple/

WORKDIR /app

# 复制后端依赖文件
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制后端代码
COPY backend/ /app/backend/

# 复制本地模型文件
COPY models/ /app/models/

# 暴露端口
EXPOSE 8000

# 启动后端
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
