#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Hermes Windows Panel - Hermes AI 启动控制台（Windows 原生版）
"""
import subprocess
import json
import os
import sys
import threading
import time
import sqlite3
import re
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory

# PyInstaller 打包后的资源路径
if getattr(sys, 'frozen', False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, static_folder=None)

# ============================================================
# 设置持久化（存到 exe 同级目录，重启不丢）
# ============================================================
def get_settings_path():
    """获取 settings.json 路径"""
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
    else:
        base = BASE_DIR
    path = os.path.join(base, 'data')
    os.makedirs(path, exist_ok=True)
    return os.path.join(path, 'settings.json')

def load_settings():
    """加载设置"""
    path = get_settings_path()
    defaults = {
        'theme': 'light',
        'font_size': 14,
        'hermes_cli': '',
        'hermes_home': '',
    }
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return {**defaults, **json.load(f)}
    except:
        return defaults

def save_settings(data):
    """保存设置"""
    path = get_settings_path()
    current = load_settings()
    current.update(data)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(current, f, ensure_ascii=False, indent=2)
    return current

# ============================================================
# 动态获取 Hermes 路径
# ============================================================
def get_hermes_cli():
    """从设置读取 Hermes CLI 路径"""
    settings = load_settings()
    return settings.get('hermes_cli', '')

def get_hermes_home():
    """从设置读取 Hermes 配置目录"""
    settings = load_settings()
    return settings.get('hermes_home', '')

# ============================================================
# Windows 原生工具函数
# ============================================================
def run_hermes(args, timeout=30):
    """直接调本地 hermes CLI（隐藏命令行窗口）"""
    try:
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        result = subprocess.run(
            ["hermes"] + args,
            capture_output=True,
            timeout=timeout,
            encoding='utf-8', errors='replace',
            startupinfo=startupinfo
        )
        return result.stdout, result.stderr, result.returncode
    except FileNotFoundError:
        return "", "hermes 命令未找到，请确认已在 PATH 中", -1
    except subprocess.TimeoutExpired:
        return "", "命令执行超时", -1

def open_terminal(command):
    """打开 Windows 终端窗口执行命令（窗口保持打开）"""
    try:
        subprocess.Popen(
            f'start "Hermes" cmd /k {command}',
            shell=True
        )
        return True
    except Exception:
        return False

# ============================================================
# 数据获取
# ============================================================
def get_profile_db_path(profile):
    """获取 profile 对应的 state.db 路径（Windows 路径）"""
    home = get_hermes_home()
    if not home:
        return ""
    home = home.replace('/', os.sep).replace('\\', os.sep)
    if profile == "default":
        return os.path.join(home, "state.db")
    return os.path.join(home, "profiles", profile, "state.db")

def parse_profile_list(text):
    """解析 hermes profile list 输出"""
    profiles = []
    for line in text.strip().split('\n'):
        line = line.strip()
        if not line or 'Profile' in line or not any(c.isalpha() for c in line):
            continue
        words = [w for w in line.split() if w.strip() and w not in ('—', '-', '─', '═')]
        if len(words) >= 3:
            name = words[0].replace('◆', '').strip()
            if name and len(name) < 30:
                profiles.append({'name': name, 'model': words[1], 'gateway': words[2]})
    return profiles

def parse_skills_list(text):
    """解析 hermes skills list 输出"""
    skills = []
    in_table = False
    for line in text.strip().split('\n'):
        line = line.strip()
        if not line:
            continue
        if 'Name' in line and 'Category' in line:
            in_table = True
            continue
        if in_table and (line.startswith('└') or line.startswith('0 hub')):
            break
        if in_table and line.startswith('│'):
            parts = [p.strip() for p in line.split('│')]
            if len(parts) >= 4:
                name = parts[1]
                category = parts[2]
                status = parts[-1]
                if name and not name.startswith('─'):
                    skills.append({'name': name, 'category': category, 'status': status})
    return skills

def hermes_cmd(profile, args, timeout=30):
    """对指定 profile 执行 hermes 命令（兼容旧接口）"""
    cmd_args = ["-p", profile] + args
    return run_hermes(cmd_args, timeout=timeout)

# ============================================================
# API 路由
# ============================================================
@app.route('/')
def index():
    return send_from_directory(os.path.join(BASE_DIR, 'frontend'), 'index.html')

@app.route('/photos/<path:path>')
def serve_photos(path):
    return send_from_directory(os.path.join(BASE_DIR, 'photos'), path)

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory(os.path.join(BASE_DIR, 'frontend'), path)

# ---- 设置 ----
@app.route('/api/settings', methods=['GET', 'POST'])
def api_settings():
    if request.method == 'POST':
        data = request.get_json()
        saved = save_settings(data)
        return jsonify(saved)
    return jsonify(load_settings())

# ---- 首次设置 / 检测 Hermes ----
@app.route('/api/setup/detect', methods=['POST'])
def api_setup_detect():
    """自动检测 Windows 上的 Hermes 位置"""
    # 1. 检测 PATH 中是否有 hermes（隐藏窗口）
    try:
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        where_result = subprocess.run(
            ["where", "hermes"],
            capture_output=True, timeout=10,
            encoding='utf-8', errors='replace',
            startupinfo=startupinfo
        )
        if where_result.returncode == 0:
            cli_path = where_result.stdout.strip().split('\n')[0]
        else:
            cli_path = ""
    except:
        cli_path = ""

    if not cli_path:
        # 2. 扫描常见位置
        candidates = [
            os.path.expandvars(r"%LOCALAPPDATA%\hermes\hermes-agent\venv\Scripts\hermes.exe"),
            os.path.expandvars(r"%USERPROFILE%\.local\bin\hermes.exe"),
            os.path.expandvars(r"%APPDATA%\Python\Scripts\hermes.exe"),
            os.path.expandvars(r"%USERPROFILE%\AppData\Roaming\Python\Scripts\hermes.exe"),
        ]
        for p in candidates:
            if os.path.isfile(p):
                cli_path = p
                break

    if not cli_path:
        return jsonify({'error': '未找到 Hermes，请确认已安装并添加到系统 PATH'}), 400

    # 3. 获取版本
    ver_out, _, ver_code = run_hermes(["--version"])
    version = ver_out.strip().split('\n')[0][:80] if ver_out else "未知"

    # 4. 获取配置目录
    # 从 hermes config show 输出中解析 Config 路径
    config_out, _, config_code = run_hermes(["config", "show"])
    hermes_home = ""
    for line in config_out.split('\n'):
        if "Config:" in line and ":" in line:
            parts = line.split(":", 1)
            if len(parts) >= 2:
                cfg_path = parts[1].strip()
                hermes_home = os.path.dirname(cfg_path)
                break
    if not hermes_home:
        # 从 CLI 路径推导
        cli_dir = os.path.dirname(cli_path)
        # hermes.exe 在 hermes-agent\venv\Scripts\ -> 退回三级
        hermes_home = os.path.dirname(os.path.dirname(os.path.dirname(cli_dir)))

    # 5. 同时检测 ~/.hermes/ 是否存在
    user_hermes = os.path.expanduser("~/.hermes")

    return jsonify({
        'hermes_cli': cli_path,
        'hermes_home': hermes_home,
        'user_hermes': user_hermes,
        'version': version,
    })

# ---- Profile ----
@app.route('/api/profiles')
def api_profiles():
    stdout, stderr, code = run_hermes(["profile", "list"])
    if code != 0:
        return jsonify({'profiles': []})
    return jsonify({'profiles': parse_profile_list(stdout)})

@app.route('/api/profile/<name>')
def api_profile_detail(name):
    stdout, stderr, code = hermes_cmd(name, ["profile", "show", name])
    info = {}
    for line in stdout.strip().split('\n'):
        if ':' in line:
            k, v = line.split(':', 1)
            info[k.strip().lower()] = v.strip()
    return jsonify({
        'name': name,
        'model': info.get('model', 'unknown'),
        'skills_count': info.get('skills', '0'),
    })

@app.route('/api/profile/<name>/model', methods=['POST'])
def api_set_model(name):
    """切换模型（修改 config.yaml）"""
    data = request.get_json()
    model = data.get('model', '')
    if not model:
        return jsonify({'error': '模型名不能为空'}), 400
    home = get_hermes_home()
    if not home:
        return jsonify({'error': 'Hermes 路径未配置'}), 400
    cfg_path = os.path.join(home, "profiles", name, "config.yaml") if name != "default" else os.path.join(home, "config.yaml")
    if not os.path.isfile(cfg_path):
        return jsonify({'error': f'配置文件不存在: {cfg_path}'}), 400
    try:
        with open(cfg_path, 'r', encoding='utf-8') as f:
            content = f.read()
        content = re.sub(r'^model:\s*.*', f'model: {model}', content, flags=re.MULTILINE)
        provider = data.get('provider', '')
        if provider:
            content = re.sub(r'^\s+provider:\s*.*', f'  provider: {provider}', content, flags=re.MULTILINE)
        with open(cfg_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return jsonify({'status': 'ok', 'model': model})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ---- 新建 Profile ----
@app.route('/api/profile', methods=['POST'])
def api_create_profile():
    data = request.get_json()
    name = data.get('name', '').strip()
    if not name:
        return jsonify({'error': '名称不能为空'}), 400
    stdout, stderr, code = run_hermes(["profile", "create", name])
    if code != 0:
        return jsonify({'error': stderr or '创建失败'}), 500
    return jsonify({'status': 'ok', 'name': name})

@app.route('/api/profile/<name>/delete', methods=['POST'])
def api_delete_profile(name):
    """删除 Profile"""
    stdout, stderr, code = run_hermes(["profile", "delete", name])
    if code != 0:
        return jsonify({'error': stderr or '删除失败'}), 500
    return jsonify({'status': 'ok'})

@app.route('/api/profile/<name>/sessions/<session_id>/delete', methods=['POST'])
def api_delete_session(name, session_id):
    """删除会话"""
    stdout, stderr, code = hermes_cmd(name, ["sessions", "delete", "--yes", session_id])
    if code != 0:
        return jsonify({'error': stderr or '删除失败'}), 500
    return jsonify({'status': 'ok'})

# ---- 会话 ----
@app.route('/api/profile/<name>/sessions')
def api_profile_sessions(name):
    """会话列表，支持排序和搜索（直接本地 SQLite）"""
    sort = request.args.get('sort', 'ended_at')
    search = request.args.get('search', '').strip()
    db_path = get_profile_db_path(name)
    if not db_path or not os.path.isfile(db_path):
        return jsonify({'sessions': []})
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        order_map = {
            'ended_at': 'COALESCE(ended_at, started_at) DESC',
            'started_at': 'started_at DESC',
            'message_count': 'message_count DESC',
        }
        order_sql = order_map.get(sort, 'COALESCE(ended_at, started_at) DESC')
        if search:
            safe_search = search.replace("'", "''")
            where_sql = f"WHERE (title LIKE '%{safe_search}%' OR id LIKE '%{safe_search}%')"
        else:
            where_sql = ""
        sql = f"SELECT id, title, started_at, ended_at, message_count, source FROM sessions {where_sql} ORDER BY {order_sql} LIMIT 100"
        cursor = conn.execute(sql)
        source_map = {"qqbot": "qqbot", "telegram": "telegram", "discord": "discord",
                      "whatsapp": "whatsapp", "slack": "slack", "sms": "sms", "web": "web"}
        sessions = []
        for row in cursor.fetchall():
            ts = row['ended_at'] or row['started_at']
            dt = time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)) if ts else ""
            label = (row['title'] or "(无标题)")[:60]
            src = row['source']
            if src and src != "cli" and not label.startswith("["):
                prefix = source_map.get(src, src)
                label = f"[{prefix}]{label}"
            sessions.append({
                'id': row['id'],
                'title': label,
                'last_active': dt,
                'message_count': row['message_count'] or 0,
            })
        conn.close()
        return jsonify({'sessions': sessions})
    except Exception as e:
        return jsonify({'sessions': [], 'error': str(e)})

@app.route('/api/profile/<name>/sessions/<session_id>')
def api_session_detail(name, session_id):
    db_path = get_profile_db_path(name)
    if not db_path or not os.path.isfile(db_path):
        return jsonify({'messages': []})
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.execute(
            "SELECT role, content, timestamp FROM messages WHERE session_id=? AND active=1 ORDER BY id",
            (session_id,)
        )
        messages = []
        for row in cursor.fetchall():
            ts = row['timestamp']
            ts_str = time.strftime("%Y-%m-%d %H:%M", time.localtime(ts)) if ts else ""
            messages.append({
                'role': row['role'],
                'content': (row['content'] or "")[:300],
                'timestamp': ts_str,
            })
        conn.close()
        return jsonify({'messages': messages})
    except Exception as e:
        return jsonify({'messages': []})

# ---- 会话重命名 ----
@app.route('/api/profile/<name>/sessions/<session_id>/rename', methods=['POST'])
def api_rename_session(name, session_id):
    """重命名会话"""
    data = request.get_json()
    title = data.get('title', '').strip()
    if not title:
        return jsonify({'error': '标题不能为空'}), 400
    db_path = get_profile_db_path(name)
    if not db_path or not os.path.isfile(db_path):
        return jsonify({'error': 'Hermes 路径未配置'}), 400
    try:
        conn = sqlite3.connect(db_path)
        conn.execute("UPDATE sessions SET title=? WHERE id=?", (title, session_id))
        conn.commit()
        conn.close()
        return jsonify({'status': 'ok', 'title': title})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ---- 批量删除会话 ----
@app.route('/api/profile/<name>/sessions/batch-delete', methods=['POST'])
def api_batch_delete_sessions(name):
    """批量删除会话"""
    data = request.get_json()
    ids = data.get('ids', [])
    if not ids:
        return jsonify({'error': '未选择会话'}), 400
    errors = []
    for sid in ids:
        stdout, stderr, code = hermes_cmd(name, ["sessions", "delete", "--yes", sid])
        if code != 0:
            errors.append(sid)
    return jsonify({'status': 'ok', 'deleted': len(ids) - len(errors), 'errors': errors})

# ---- 日志查看器 ----
@app.route('/api/profile/<name>/logs')
def api_profile_logs(name):
    """获取日志内容"""
    log_type = request.args.get('type', 'agent')
    lines = request.args.get('lines', '100')
    stdout, stderr, code = hermes_cmd(name, ["logs", log_type, "-n", lines])
    if code != 0:
        return jsonify({'error': stderr or '获取日志失败', 'content': ''})
    return jsonify({'content': stdout})

@app.route('/api/profile/<name>/logs/list')
def api_logs_list(name):
    """获取可用日志文件列表"""
    stdout, stderr, code = hermes_cmd(name, ["logs", "list"])
    if code != 0:
        return jsonify({'error': stderr or '获取日志列表失败', 'files': []})
    return jsonify({'files': stdout})

# ---- 网络诊断 ----
@app.route('/api/diagnose')
def api_diagnose():
    """网络诊断"""
    results = []

    # 1. 检查 Hermes CLI
    stdout, stderr, code = run_hermes(["--version"])
    if code == 0:
        ver = stdout.strip().split('\n')[0][:60]
        results.append({'name': 'Hermes CLI', 'status': 'ok', 'detail': ver})
    else:
        results.append({'name': 'Hermes CLI', 'status': 'error', 'detail': 'Hermes 未找到或未响应'})

    # 2. 检查网关状态
    gw_out, gw_err, gw_code = run_hermes(["gateway", "status"])
    if gw_code == 0:
        status_line = gw_out.strip().split('\n')[0][:60] if gw_out.strip() else "运行中"
        results.append({'name': '网关状态', 'status': 'ok', 'detail': status_line})
    else:
        results.append({'name': '网关状态', 'status': 'warn', 'detail': '网关未运行或无法获取状态'})

    # 3. 检查代理
    http_proxy = os.environ.get('http_proxy', '') or os.environ.get('HTTP_PROXY', '')
    https_proxy = os.environ.get('https_proxy', '') or os.environ.get('HTTPS_PROXY', '')
    if http_proxy or https_proxy:
        results.append({'name': '代理配置', 'status': 'warn', 'detail': f'http={http_proxy or "无"} https={https_proxy or "无"}'})
    else:
        results.append({'name': '代理配置', 'status': 'ok', 'detail': '无代理配置'})

    # 4. 检查配置目录
    home = get_hermes_home()
    if home and os.path.isdir(home):
        results.append({'name': '配置目录', 'status': 'ok', 'detail': home})
    else:
        results.append({'name': '配置目录', 'status': 'error', 'detail': '配置目录不可访问'})

    return jsonify({'results': results})

# ---- 检查更新 ----
@app.route('/api/version/check')
def api_version_check():
    """检查 Hermes 更新"""
    stdout, stderr, code = run_hermes(["version"])
    update_available = False
    version_line = ''
    commit_info = ''
    for line in stdout.split('\n'):
        if 'Hermes Agent' in line:
            version_line = line.strip()[:80]
        if 'Update available' in line or 'Up to date' in line:
            commit_info = line.strip()[:80]
            update_available = 'Update available' in line
    return jsonify({
        'version': version_line,
        'update_info': commit_info,
        'update_available': update_available,
    })

# ---- 打开终端 ----
@app.route('/api/terminal/open', methods=['POST'])
def api_terminal_open():
    """打开 Windows 终端"""
    if open_terminal(""):
        return jsonify({'status': 'ok'})
    return jsonify({'error': '无法打开终端'}), 500

# ---- Skills ----
@app.route('/api/profile/<name>/skills')
def api_profile_skills(name):
    stdout, stderr, code = hermes_cmd(name, ["skills", "list"])
    skills = parse_skills_list(stdout)
    categories = {}
    for s in skills:
        cat = s['category'] or '其他'
        categories.setdefault(cat, []).append(s['name'])
    return jsonify({'skills': skills, 'categories': categories, 'total': len(skills)})

# ---- MCP ----
@app.route('/api/profile/<name>/mcp')
def api_profile_mcp(name):
    stdout, stderr, code = hermes_cmd(name, ["mcp", "list"])
    servers = []
    for line in stdout.strip().split('\n'):
        line = line.strip()
        if not line or 'No MCP' in line or 'Add one' in line or line.startswith('hermes mcp'):
            continue
        servers.append(line)
    return jsonify({'servers': servers, 'has_servers': len(servers) > 0})

# ---- 启动/恢复会话 ----
@app.route('/api/profile/<name>/launch', methods=['POST'])
def api_launch_profile(name):
    """打开终端启动指定 profile 的 Hermes 会话"""
    if open_terminal(f"hermes -p {name}"):
        return jsonify({'status': 'ok'})
    return jsonify({'error': '无法启动终端'}), 500

@app.route('/api/profile/<name>/resume/<session_id>', methods=['POST'])
def api_resume_session(name, session_id):
    """打开终端恢复指定会话"""
    if open_terminal(f"hermes -p {name} chat --resume {session_id}"):
        return jsonify({'status': 'ok'})
    return jsonify({'error': '无法启动终端'}), 500

# ============================================================
# 启动
# ============================================================
def run_flask():
    app.run(host='127.0.0.1', port=8081, debug=False, use_reloader=False)

def main():
    print("启动 Hermes Windows Panel...")
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()
    try:
        import webview
        webview.create_window(
            title='Hermes Windows Panel', url='http://127.0.0.1:8081',
            width=1200, height=692, min_size=(800, 600),
            resizable=True, text_select=True,
        )
        webview.start()
    except ImportError:
        import webbrowser
        time.sleep(1.5)
        webbrowser.open('http://127.0.0.1:8081')
        flask_thread.join()

if __name__ == '__main__':
    main()
