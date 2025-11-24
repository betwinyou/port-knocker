FROM python:3.11-slim
WORKDIR /app
COPY . .
# 安装 Flask 框架
RUN pip install Flask
CMD ["python", "app.py"]
