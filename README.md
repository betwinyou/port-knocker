# Port Knocker - 动态端口防火墙控制系统

基于 Flask 的 Web 应用，用于动态控制 Linux 服务器防火墙规则，实现按需开放/关闭 SSH(22) 和应用端口(3000)的访问权限。

## 📁 项目结构

```
/port-knocker/
├── app.py                      # Flask 核心逻辑
├── Dockerfile                  # Docker 容器构建文件
├── docker-compose.yml          # Dokploy 部署配置
├── templates/
│   ├── login.html              # 登录页面
│   ├── dashboard.html          # 控制面板
│   └── result.html             # 操作结果页面
├── .gitignore                  # Git 忽略规则
├── docker-compose.local.yml    # 本地测试配置（已忽略）
├── run_local.bat               # 本地运行脚本
└── generate_secret_key.bat     # 密钥生成工具
```

### 核心文件说明

#### `app.py` - Flask 应用主程序
- 实现登录认证逻辑
- 处理 `/login`、`/`、`/action/<op>`、`/logout` 路由
- 获取客户端真实 IP（支持 Traefik X-Forwarded-For）
- 执行 UFW 防火墙命令（开放/关闭端口）
- 控制的端口：22（SSH）和 3000（应用端口）

#### `Dockerfile` - 容器镜像构建
- 基础镜像：`python:3.11-slim`
- 工作目录：`/app`
- 安装依赖：Flask
- 启动命令：`python app.py`

#### `docker-compose.yml` - 部署编排配置
- **端口映射**：5000:5000（可选，用于 IP 直接访问）
- **权限**：NET_ADMIN（允许修改网络规则）
- **Volume 挂载**：
  - `/usr/sbin/ufw` - UFW 命令程序
  - `/lib/x86_64-linux-gnu/libxtables.so.12` - iptables 依赖库
  - `/etc/ufw` - UFW 配置目录
  - `/var/lib/ufw` - UFW 数据目录
- **环境变量**：FLASK_SECRET_KEY、ADMIN_USER、ADMIN_PASS
- **Traefik 配置**（可选）：域名路由、HTTPS 证书

#### `templates/` - 前端模板目录
- **login.html** - 登录表单，验证用户名密码
- **dashboard.html** - 主控制面板，显示当前 IP 和 OPEN/CLOSE 按钮
- **result.html** - 操作结果展示，显示端口开关执行状态

#### `.gitignore` - 版本控制忽略规则
- 忽略 Python 缓存文件（`__pycache__`、`*.pyc`）
- 忽略 IDE 配置（`.vscode/`、`.idea/`）
- 忽略本地测试文件（`docker-compose.local.yml`）
- 忽略环境变量文件（`.env`）

#### `run_local.bat` - Windows 本地测试脚本
- 自动查找 Python 解释器（支持 Anaconda）
- 安装 Flask 依赖
- 设置测试用环境变量（用户名：admin，密码：password123）
- 启动 Flask 开发服务器

#### `generate_secret_key.bat` - 密钥生成工具
- 使用 Python secrets 模块生成 64 位随机十六进制密钥
- 用于生成 `FLASK_SECRET_KEY` 环境变量值

#### `docker-compose.local.yml` - 本地 Docker 测试（已忽略）
- 简化版配置，用于 Windows Docker Desktop 测试
- 移除了 UFW 相关的 volume 挂载和权限
- 直接映射端口 5000

## 🎯 核心功能

- ✅ **安全登录认证** - 基于环境变量的用户名密码验证
- ✅ **真实 IP 获取** - 自动提取客户端真实 IP（支持 Traefik 代理）
- ✅ **动态开放端口** - 允许当前 IP 访问端口 22 和 3000
- ✅ **快速关闭端口** - 立即删除防火墙规则，阻止访问
- ✅ **容器化部署** - 完整的 Docker 支持

## 🚀 快速部署（Dokploy）

### 1️⃣ 准备服务器环境

在 Linux 服务器上执行：

```bash
# 启用 UFW 防火墙
sudo ufw enable

# 设置默认规则（拒绝所有入站，允许所有出站）
sudo ufw default deny incoming
sudo ufw default allow outgoing

# ⚠️ 重要：保留你当前的管理端口，防止被锁死
sudo ufw allow 你的SSH端口或管理端口
```

#### ⚠️ 重要：针对禁用 root 的服务器

如果你的服务器：
- 禁用了 root 用户
- 只能使用 admin 等普通用户登录
- 需要 sudo 执行管理命令

**必须确保 UFW 配置允许容器访问**：

```bash
# 检查 UFW 配置文件权限
sudo ls -la /etc/ufw/
sudo ls -la /var/lib/ufw/

# 确保配置文件可读写（容器需要修改这些文件）
sudo chmod 644 /etc/ufw/*.rules
sudo chmod 755 /etc/ufw
sudo chmod 755 /var/lib/ufw

# 或者使用更宽松的权限（如果上面不工作）
sudo chmod -R 777 /etc/ufw
sudo chmod -R 777 /var/lib/ufw
```

**说明**：
- 容器内以 root 身份运行，但访问宿主机文件系统时受 volume 权限限制
- UFW 配置文件必须可写，否则无法添加/删除规则
- `--force` 参数避免 UFW 交互式提示，适合自动化执行

### 2️⃣ 在 Dokploy 中创建应用

1. 登录 Dokploy 控制面板
2. 创建新应用，选择 Git 部署
3. 关联 GitHub 仓库：`https://github.com/betwinyou/port-knocker`

### 3️⃣ 配置环境变量

在 Dokploy 的环境变量设置中添加：

```bash
FLASK_SECRET_KEY=生成的64位随机密钥
ADMIN_USER=你的管理员用户名
ADMIN_PASS=你的强密码
```

**生成密钥方法**：
- 双击运行 `generate_secret_key.bat`（Windows）
- 或执行：`openssl rand -hex 32`（Linux/Mac）

### 4️⃣ 选择访问方式

#### 方式 A：IP + 端口直接访问（默认配置）

- 直接部署即可
- 访问：`http://服务器IP:5000`
- 适合快速测试

#### 方式 B：域名 + HTTPS 访问

修改 `docker-compose.yml`：

```yaml
# 注释掉端口映射（可选）
# ports:
#   - "5000:5000"

# 取消 Traefik labels 注释
labels:
  - "traefik.enable=true"
  - "traefik.http.routers.knocker.rule=Host(`knocker.yourdomain.com`)"  # 改成你的域名
  - "traefik.http.routers.knocker.entrypoints=websecure"
  - "traefik.http.routers.knocker.tls.certresolver=le"
  - "traefik.http.services.knocker.loadbalancer.server.port=5000"
  - "dokploy.app_id=knocker-app"
```

### 5️⃣ 部署并测试

1. 点击部署按钮
2. 等待构建完成
3. 访问应用地址
4. 使用设置的用户名密码登录

## 🧪 本地开发测试

### Windows 环境

双击运行 `run_local.bat`，会自动：
- 安装 Flask 依赖
- 启动开发服务器
- 打开 http://localhost:5000

**注意**：Windows 环境下 UFW 命令会失败（正常现象），仅用于测试界面功能。

### 使用 Docker 本地测试

```bash
docker-compose -f docker-compose.local.yml up --build
```

访问：http://localhost:5000

## 🔧 技术栈

- **后端框架**：Flask 3.0+
- **Python 版本**：3.11
- **容器化**：Docker + Docker Compose
- **反向代理**：Traefik（可选）
- **防火墙**：UFW (Uncomplicated Firewall)

## ⚙️ 关键配置说明

### Docker 权限配置

```yaml
cap_add:
  - NET_ADMIN  # 允许容器修改网络规则
```

### 必要的 Volume 挂载

```yaml
volumes:
  - /usr/sbin/ufw:/usr/sbin/ufw:ro              # UFW 命令
  - /lib/x86_64-linux-gnu/libxtables.so.12:/lib/x86_64-linux-gnu/libxtables.so.12:ro  # 依赖库
  - /etc/ufw:/etc/ufw                           # UFW 配置
  - /var/lib/ufw:/var/lib/ufw                   # UFW 数据
```

### 端口列表

在 `app.py` 中修改要控制的端口：

```python
ports = ['22', '3000']  # 可以添加更多端口
```

## 🔒 安全建议

1. **使用强密码**：`ADMIN_PASS` 应使用复杂的随机密码
2. **定期更换密钥**：安全审计时更新 `FLASK_SECRET_KEY`
3. **限制访问来源**：仅在需要时开放端口，使用完立即关闭
4. **启用 HTTPS**：生产环境建议使用域名 + Traefik 自动 HTTPS
5. **日志监控**：定期检查 UFW 和应用日志

## 📝 使用流程

1. **访问应用** - 打开浏览器访问部署的地址
2. **登录系统** - 输入管理员用户名和密码
3. **查看当前 IP** - 系统自动显示你的真实 IP
4. **点击 OPEN** - 允许当前 IP 访问 SSH(22) 和应用(3000)
5. **进行操作** - SSH 登录或访问应用
6. **点击 CLOSE** - 完成后立即关闭端口访问
7. **退出登录** - 点击 Logout 安全退出

## ⚠️ 注意事项

1. **不要锁死自己**：在设置 UFW 默认拒绝规则前，确保保留了管理端口
2. **容器权限**：需要 `NET_ADMIN` 权限才能修改防火墙规则
3. **仅支持 Linux**：UFW 是 Linux 专用工具，Windows/Mac 仅能测试界面
4. **IP 变化**：每次 IP 变化后需要重新 OPEN 端口
5. **及时关闭**：使用完毕后立即 CLOSE，保持服务器安全

## 🐛 故障排查

### 问题：点击 OPEN/CLOSE 显示 "No such file or directory: '/usr/sbin/ufw'"

**原因**：Docker volume 挂载没有生效，容器内找不到 UFW 命令。

**解决步骤**：

1. **检查宿主机 UFW 路径**：
```bash
# 登录到服务器，查找 UFW 命令位置
which ufw
# 通常输出：/usr/sbin/ufw 或 /sbin/ufw

# 确认 UFW 已安装
ls -la /usr/sbin/ufw
ls -la /sbin/ufw
```

2. **检查容器内部**：
```bash
# 进入正在运行的容器
docker exec -it <容器ID> /bin/bash

# 查看 UFW 是否存在
ls -la /usr/sbin/ufw
ls -la /etc/ufw
ls -la /var/lib/ufw
```

3. **修复 docker-compose.yml**：

如果你的服务器 UFW 在 `/sbin/ufw` 而不是 `/usr/sbin/ufw`，需要修改：

```yaml
volumes:
  # 根据实际路径调整
  - /sbin/ufw:/usr/sbin/ufw:ro  # 注意：左边是宿主机路径，右边是容器内路径
  - /lib/x86_64-linux-gnu/libxtables.so.12:/lib/x86_64-linux-gnu/libxtables.so.12:ro
  - /etc/ufw:/etc/ufw
  - /var/lib/ufw:/var/lib/ufw
```

4. **检查依赖库路径**：
```bash
# 查找 libxtables.so 文件
find /lib -name "libxtables.so*" 2>/dev/null
find /usr/lib -name "libxtables.so*" 2>/dev/null

# 可能的路径：
# /lib/x86_64-linux-gnu/libxtables.so.12
# /usr/lib/x86_64-linux-gnu/libxtables.so.12
# /lib/aarch64-linux-gnu/libxtables.so.12 (ARM 架构)
```

5. **重新部署**：
```bash
# 在 Dokploy 中重新部署，或手动重启容器
docker-compose down
docker-compose up -d
```

### 问题：点击 OPEN/CLOSE 显示其他错误

**检查**：
- UFW 是否已启用：`sudo ufw status`
- 容器是否有 NET_ADMIN 权限
- UFW 配置文件权限：
  ```bash
  sudo chmod -R 777 /etc/ufw
  sudo chmod -R 777 /var/lib/ufw
  ```

### 问题：无法访问应用

**检查**：
- 端口 5000 是否被占用
- 防火墙是否允许 5000 端口（如果使用端口访问）
- Docker 容器是否正常运行

### 问题：登录后立即跳转回登录页

**检查**：
- `FLASK_SECRET_KEY` 是否正确设置
- 浏览器是否启用 Cookie

## 📄 许可证

MIT License

## 👨‍💻 作者

TheTIPAI

## 🔗 相关链接

- GitHub: https://github.com/betwinyou/port-knocker
- Dokploy: https://dokploy.com
