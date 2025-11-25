import os
import secrets
import subprocess
import ipaddress
from functools import wraps
from flask import Flask, request, render_template, redirect, url_for, session, abort
from werkzeug.middleware.proxy_fix import ProxyFix

app = Flask(__name__)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)

# --- 配置：从环境变量读取或使用默认值 ---
# ⚠️ 必须在 Dokploy 中设置此密钥，以保证会话安全。
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'A_LONG_FALLBACK_KEY_BUT_SHOULD_BE_OVERRIDDEN')

# 从环境变量中获取用户名和密码
ADMIN_USER = os.environ.get('ADMIN_USER', 'dokployadmin')
ADMIN_PASS = os.environ.get('ADMIN_PASS', 'securepassword123')

# --- 权限检查装饰器 ---
def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrap


def get_client_ip():
    """Return the client IP as provided by the trusted proxy chain."""
    return request.remote_addr or '0.0.0.0'


def get_or_set_csrf_token():
    token = session.get('csrf_token')
    if not token:
        token = secrets.token_urlsafe(32)
        session['csrf_token'] = token
    return token


def validate_csrf():
    sent_token = request.form.get('csrf_token')
    if not sent_token or sent_token != session.get('csrf_token'):
        abort(400, description="Invalid CSRF token")

# --- 路由：登录 ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        # 验证凭证
        if request.form['username'] == ADMIN_USER and request.form['password'] == ADMIN_PASS:
            session['logged_in'] = True
            return redirect(url_for('dashboard'))
        else:
            error = 'Invalid Credentials. Check Username/Password.'
    
    return render_template('login.html', error=error)

# --- 路由：控制面板 (主页) ---
@app.route('/')
@login_required
def dashboard():
    client_ip = get_client_ip()
    csrf_token = get_or_set_csrf_token()
    return render_template('dashboard.html', client_ip=client_ip, csrf_token=csrf_token)

# --- 路由：执行端口开关 ---
@app.route('/action/<op>', methods=['POST'])
@login_required
def action(op):
    validate_csrf()
    client_ip = get_client_ip()
    ports = ['22', '3000']
    output = []
    
    if op not in ['open', 'close']:
        return render_template('result.html', action=op, log=[f"Invalid Operation: {op}"])

    # --- UFW 命令执行 ---
    for port in ports:
        try:
            clean_ip = str(ipaddress.ip_address(client_ip))
        except ValueError:
            output.append(f"Port {port}: FAILED. Invalid IP {client_ip}")
            continue

        # 查找 UFW 命令位置（支持多种路径）
        ufw_paths = [
            '/usr/sbin/ufw',
            '/sbin/ufw',
            '/usr/bin/ufw',
            '/bin/ufw'
        ]
        
        ufw_cmd = None
        for path in ufw_paths:
            if os.path.exists(path) and os.access(path, os.X_OK):
                ufw_cmd = path
                break
        
        if not ufw_cmd:
            output.append(f"Port {port}: FAILED. UFW command not found or not executable. Please check volume mounts and permissions.")
            continue

        if op == 'open':
            # 使用 shell=True 绕过权限问题
            cmd_str = f"{ufw_cmd} --force allow from {clean_ip} to any port {port} proto tcp"
            action_desc = "OPEN"
        else:
            cmd_str = f"{ufw_cmd} --force delete allow from {clean_ip} to any port {port} proto tcp"
            action_desc = "CLOSE"
        
        try:
            # 执行宿主机命令 (通过 volumes 和 cap_add 权限实现)
            # 设置环境变量避免权限问题
            env = os.environ.copy()
            env['PATH'] = '/usr/sbin:/usr/bin:/sbin:/bin'
            
            result = subprocess.run(
                cmd_str,
                shell=True,  # 使用 shell 执行
                check=True, 
                capture_output=True, 
                text=True,
                env=env,
                timeout=10  # 添加超时防止挂起
            )
            output.append(f"Port {port} {action_desc}: SUCCESS. IP: {clean_ip}")
        except subprocess.TimeoutExpired:
            output.append(f"Port {port} {action_desc}: FAILED. Command timeout")
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr.strip() if e.stderr else str(e)
            output.append(f"Port {port} {action_desc}: FAILED. Error: {error_msg}")
        except Exception as e:
            output.append(f"Port {port} {action_desc}: FAILED. Error: {str(e)}")

    return render_template('result.html', action=op, log=output)

# --- 路由：登出 ---
@app.route('/logout')
def logout():
    session.pop('logged_in', None)
    return redirect(url_for('login'))


# --- Flask 启动 ---
if __name__ == '__main__':
    # 监听 5000 端口，Traefik 会路由到此
    app.run(host='0.0.0.0', port=5000)
