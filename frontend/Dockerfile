FROM docker.1ms.run/library/python:3.12-slim

# 设置中科大 PyPI 镜像源
ENV PIP_INDEX_URL=https://pypi.mirrors.ustc.edu.cn/simple/

WORKDIR /app

# 复制前端依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制前端代码（包括 templates 目录）
COPY . .

# 暴露端口
EXPOSE 8501

# 启动前端
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
