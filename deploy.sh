#!/bin/bash
# Port Knocker 独立部署脚本
# 使用方法: chmod +x deploy.sh && sudo ./deploy.sh

set -e

echo "=================================="
echo "Port Knocker 独立部署脚本"
echo "=================================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查是否以 root 运行
if [ "$EUID" -ne 0 ]; then 
    echo -e "${RED}错误: 请使用 sudo 运行此脚本${NC}"
    exit 1
fi

# 配置变量（请修改这些值）
CONTAINER_NAME="port-knocker"
IMAGE_NAME="port-knocker:latest"
PORT="5000"

# 提示用户输入配置
echo -e "${YELLOW}请输入配置信息:${NC}"
read -p "管理员用户名 (默认: admin): " ADMIN_USER
ADMIN_USER=${ADMIN_USER:-admin}

read -sp "管理员密码: " ADMIN_PASS
echo ""

if [ -z "$ADMIN_PASS" ]; then
    echo -e "${RED}错误: 密码不能为空${NC}"
    exit 1
fi

# 生成随机密钥
FLASK_SECRET_KEY=$(openssl rand -hex 32)
echo -e "${GREEN}✓ 已生成随机密钥${NC}"

# 检查并停止旧容器
if docker ps -a | grep -q "$CONTAINER_NAME"; then
    echo -e "${YELLOW}停止并删除旧容器...${NC}"
    docker stop $CONTAINER_NAME 2>/dev/null || true
    docker rm $CONTAINER_NAME 2>/dev/null || true
fi

# 构建镜像
echo -e "${YELLOW}构建 Docker 镜像...${NC}"
docker build -t $IMAGE_NAME .

# 启用 UFW
echo -e "${YELLOW}配置 UFW 防火墙...${NC}"
ufw --force enable
ufw default deny incoming
ufw default allow outgoing

# 允许当前 SSH 端口
SSH_PORT=$(ss -tlnp | grep sshd | awk '{print $4}' | cut -d: -f2 | head -n1)
if [ ! -z "$SSH_PORT" ]; then
    echo -e "${GREEN}检测到 SSH 端口: $SSH_PORT${NC}"
    ufw allow $SSH_PORT/tcp
fi

# 允许应用端口
ufw allow $PORT/tcp
echo -e "${GREEN}✓ UFW 配置完成${NC}"

# 运行容器
echo -e "${YELLOW}启动 Port Knocker 容器...${NC}"
docker run -d \
    --name $CONTAINER_NAME \
    --privileged \
    --restart unless-stopped \
    --network host \
    -e FLASK_SECRET_KEY="$FLASK_SECRET_KEY" \
    -e ADMIN_USER="$ADMIN_USER" \
    -e ADMIN_PASS="$ADMIN_PASS" \
    $IMAGE_NAME

# 等待容器启动
sleep 3

# 检查容器状态
if docker ps | grep -q "$CONTAINER_NAME"; then
    echo ""
    echo -e "${GREEN}=================================="
    echo "✓ 部署成功！"
    echo "==================================${NC}"
    echo ""
    echo "访问地址: http://$(hostname -I | awk '{print $1}'):$PORT"
    echo "用户名: $ADMIN_USER"
    echo "密码: (你刚才输入的密码)"
    echo ""
    echo -e "${YELLOW}提示:${NC}"
    echo "- 使用 'sudo docker logs $CONTAINER_NAME' 查看日志"
    echo "- 使用 'sudo docker stop $CONTAINER_NAME' 停止服务"
    echo "- 使用 'sudo docker start $CONTAINER_NAME' 启动服务"
    echo ""
else
    echo -e "${RED}✗ 部署失败，请检查日志: sudo docker logs $CONTAINER_NAME${NC}"
    exit 1
fi
