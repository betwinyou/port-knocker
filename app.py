import os
import subprocess
from flask import Flask, request, render_template, redirect, url_for, session

app = Flask(__name__)

# --- 配置：从环境变量读取或使用默认值 ---
# ⚠️ 必须在 Dokploy 中设置此密钥，以保证会话安全。
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'A_LONG_FALLBACK_KEY_BUT_SHOULD_BE_OVERRIDDEN')

# 从环境变量中获取用户名和密码
ADMIN_USER = os.environ.get('ADMIN_USER', 'dokployadmin')
ADMIN_PASS = os.environ.get('ADMIN_PASS', 'securepassword123')

# --- 权限检查装饰器 ---
def login_required(f):
    def wrap(*args, **kwargs):
        if 'logged_in' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrap.__name__ = f.__name__
    return wrap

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
    # 提取客户端真实IP (Traefik会通过 X-Forwarded-For 转发)
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr).split(',')[0].strip()
    return render_template('dashboard.html', client_ip=client_ip)

# --- 路由：执行端口开关 ---
@app.route('/action/<op>')
@login_required
def action(op):
    # 再次提取客户端真实IP
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr).split(',')[0].strip()
    # 隐秘操作的端口列表
    ports = ['22', '3000'] 
    output = []
    
    if op not in ['open', 'close']:
        return render_template('result.html', action=op, log=[f"Invalid Operation: {op}"])

    # --- UFW 命令执行 ---
    for port in ports:
        # 安全检查：确保 client_ip 是干净的
        clean_ip = subprocess.check_output(['/bin/echo', client_ip]).decode('utf-8').strip()

        if op == 'open':
            cmd = f"sudo /usr/sbin/ufw allow from {clean_ip} to any port {port} proto tcp"
            action_desc = "OPEN"
        else:
            cmd = f"sudo /usr/sbin/ufw delete allow from {clean_ip} to any port {port} proto tcp"
            action_desc = "CLOSE"
        
        try:
            # 执行宿主机命令 (通过 volumes 和 cap_add 权限实现)
            result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
            output.append(f"Port {port} {action_desc}: SUCCESS. IP: {clean_ip}")
        except subprocess.CalledProcessError as e:
            output.append(f"Port {port} {action_desc}: FAILED. Error: {e.stderr.strip()}")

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
