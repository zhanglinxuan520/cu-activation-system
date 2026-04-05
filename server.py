# -*- coding: utf-8 -*-
import os
import json
import hashlib
import webbrowser
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

# ============== 配置区域 ==============
ADMIN_KEY = "CU_ADMIN_888"
PORT = 8888
# ===================================

DATA_FILE = "database.json"
UPLOAD_DIR = "uploads"

def init_data():
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({"cards": [], "files": []}, f, ensure_ascii=False, indent=2)
    if not os.path.exists(UPLOAD_DIR):
        os.makedirs(UPLOAD_DIR)

def read_db():
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def write_db(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def parse_multipart(content_type, body):
    boundary = content_type.split("boundary=")[1].encode()
    parts = body.split(boundary)
    result = {}
    for part in parts:
        if b'Content-Disposition' in part:
            name_start = part.find(b'name="') + 6
            name_end = part.find(b'"', name_start)
            name = part[name_start:name_end].decode()
            
            filename_start = part.find(b'filename="')
            if filename_start != -1:
                filename_start += 10
                filename_end = part.find(b'"', filename_start)
                filename = part[filename_start:filename_end].decode()
                content_start = part.find(b'\r\n\r\n') + 4
                content_end = part.rfind(b'\r\n')
                content = part[content_start:content_end]
                result[name] = {'filename': filename, 'content': content}
            else:
                value_start = part.find(b'\r\n\r\n') + 4
                value_end = part.rfind(b'\r\n')
                value = part[value_start:value_end].decode()
                result[name] = value
    return result

# ==================== HTML页面 ====================

INDEX_HTML = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>CU科技激活系统</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            min-height: 100vh;
            background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 100%);
            display: flex;
            justify-content: center;
            align-items: center;
            font-family: 'Segoe UI', sans-serif;
            position: relative;
        }
        body::before {
            content: '';
            position: fixed;
            top: 0; left: 0;
            width: 100%; height: 100%;
            background-image: linear-gradient(rgba(0,255,255,0.05) 1px, transparent 1px),
                              linear-gradient(90deg, rgba(0,255,255,0.05) 1px, transparent 1px);
            background-size: 50px 50px;
        }
        body::after {
            content: '';
            position: fixed;
            top: -50%; left: -50%;
            width: 200%; height: 200%;
            background: radial-gradient(circle, rgba(0,255,255,0.1) 0%, transparent 70%);
            animation: rotate 20s linear infinite;
        }
        @keyframes rotate {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
        }
        .container {
            background: rgba(10,14,39,0.7);
            backdrop-filter: blur(20px);
            border-radius: 30px;
            padding: 50px;
            width: 500px;
            border: 1px solid rgba(0,255,255,0.3);
            box-shadow: 0 0 50px rgba(0,255,255,0.2);
            z-index: 1;
        }
        h1 {
            text-align: center;
            font-size: 32px;
            background: linear-gradient(135deg, #00ffff, #ff00ff);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            margin-bottom: 30px;
        }
        input {
            width: 100%;
            padding: 15px;
            background: rgba(0,0,0,0.5);
            border: 1px solid rgba(0,255,255,0.3);
            border-radius: 15px;
            color: #00ffff;
            font-size: 16px;
            margin-bottom: 20px;
        }
        button {
            width: 100%;
            padding: 15px;
            background: linear-gradient(135deg, #00ffff, #0088ff);
            border: none;
            border-radius: 15px;
            color: #0a0e27;
            font-size: 18px;
            font-weight: bold;
            cursor: pointer;
        }
        .support {
            position: fixed;
            bottom: 20px;
            right: 20px;
            color: rgba(0,255,255,0.6);
            font-size: 14px;
            z-index: 1;
        }
        .message {
            margin-top: 15px;
            text-align: center;
            color: #ff4444;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>CU科技激活系统</h1>
        <input type="text" id="cardInput" placeholder="请输入激活卡密">
        <button onclick="activate()">激活系统</button>
        <div class="message" id="message"></div>
    </div>
    <div class="support">
        无法激活？没有卡密？<br>
        联系客服：3802932981
    </div>
    <script>
        async function activate() {
            const card = document.getElementById('cardInput').value.trim();
            if (!card) {
                document.getElementById('message').innerHTML = '请输入卡密';
                return;
            }
            const response = await fetch('/api/verify', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({card: card})
            });
            const data = await response.json();
            if (data.success) {
                localStorage.setItem('cu_card', card);
                window.location.href = '/payment?card=' + encodeURIComponent(card);
            } else {
                document.getElementById('message').innerHTML = '卡密无效或已被使用';
            }
        }
    </script>
</body>
</html>'''

PAYMENT_HTML = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>付款界面 - CU科技</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            min-height: 100vh;
            background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 100%);
            display: flex;
            justify-content: center;
            align-items: center;
            font-family: 'Segoe UI', sans-serif;
        }
        .container {
            background: rgba(10,14,39,0.8);
            backdrop-filter: blur(20px);
            border-radius: 30px;
            padding: 60px;
            text-align: center;
            border: 1px solid rgba(0,255,255,0.3);
        }
        h1 {
            font-size: 36px;
            background: linear-gradient(135deg, #00ffff, #ff00ff);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            margin-bottom: 40px;
        }
        .contact {
            font-size: 24px;
            color: #00ffff;
            margin: 30px 0;
            padding: 20px;
            border: 1px dashed rgba(0,255,255,0.5);
            border-radius: 15px;
        }
        button {
            padding: 15px 40px;
            background: linear-gradient(135deg, #00ff88, #00ccff);
            border: none;
            border-radius: 50px;
            color: #0a0e27;
            font-size: 18px;
            font-weight: bold;
            cursor: pointer;
        }
        .corner {
            position: fixed;
            bottom: 20px;
            right: 20px;
            color: rgba(0,255,255,0.6);
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>cu科技付款界面</h1>
        <div class="contact">联系客服：3802932981</div>
        <button onclick="nextPage()">我已付款</button>
    </div>
    <div class="corner">CU科技</div>
    <script>
        function nextPage() {
            const urlParams = new URLSearchParams(window.location.search);
            const card = urlParams.get('card');
            window.location.href = '/download?card=' + encodeURIComponent(card);
        }
    </script>
</body>
</html>'''

DOWNLOAD_HTML = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>下载空间 - CU科技</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            min-height: 100vh;
            background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 100%);
            font-family: 'Segoe UI', sans-serif;
            padding: 40px;
        }
        .container {
            max-width: 800px;
            margin: 0 auto;
            background: rgba(10,14,39,0.8);
            backdrop-filter: blur(20px);
            border-radius: 30px;
            padding: 40px;
            border: 1px solid rgba(0,255,255,0.3);
        }
        h1 {
            text-align: center;
            background: linear-gradient(135deg, #00ffff, #ff00ff);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            margin-bottom: 30px;
        }
        .file-item {
            background: rgba(0,255,255,0.1);
            border: 1px solid rgba(0,255,255,0.3);
            border-radius: 15px;
            padding: 15px;
            margin-bottom: 15px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .file-name {
            color: #00ffff;
        }
        .download-btn {
            background: linear-gradient(135deg, #00ff88, #00ccff);
            padding: 8px 20px;
            border-radius: 20px;
            color: #0a0e27;
            text-decoration: none;
            font-weight: bold;
        }
        .empty {
            text-align: center;
            color: rgba(0,255,255,0.5);
            padding: 40px;
        }
        .admin-link {
            position: fixed;
            bottom: 20px;
            left: 20px;
            font-size: 12px;
        }
        a { color: rgba(0,255,255,0.4); text-decoration: none; }
    </style>
</head>
<body>
    <div class="container">
        <h1>进入空间下载辅助</h1>
        <div id="fileList" class="empty">加载中...</div>
    </div>
    <div class="admin-link"><a href="/admin">管理员入口</a></div>
    <script>
        const card = new URLSearchParams(location.search).get('card');
        if (!card) location.href = '/';
        
        async function loadFiles() {
            const response = await fetch('/api/get-files', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({card: card})
            });
            if (!response.ok) { location.href = '/'; return; }
            const data = await response.json();
            const container = document.getElementById('fileList');
            if (data.files.length === 0) {
                container.innerHTML = '<div class="empty">暂无可用文件</div>';
                return;
            }
            container.innerHTML = data.files.map(f => `
                <div class="file-item">
                    <span class="file-name">📁 ${f.name}</span>
                    <a href="/api/download/${f.filename}?card=${encodeURIComponent(card)}" class="download-btn">下载</a>
                </div>
            `).join('');
        }
        loadFiles();
    </script>
</body>
</html>'''

ADMIN_HTML = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>管理后台 - CU科技</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            min-height: 100vh;
            background: linear-gradient(135deg, #0a0e27 0%, #1a1f3a 100%);
            font-family: 'Segoe UI', sans-serif;
            padding: 40px;
        }
        .container {
            max-width: 900px;
            margin: 0 auto;
            background: rgba(10,14,39,0.9);
            backdrop-filter: blur(20px);
            border-radius: 30px;
            padding: 40px;
            border: 1px solid rgba(0,255,255,0.3);
        }
        h1, h2 { color: #00ffff; margin-bottom: 20px; }
        .section {
            margin-bottom: 40px;
            padding: 20px;
            background: rgba(0,0,0,0.3);
            border-radius: 20px;
        }
        input, textarea {
            width: 100%;
            padding: 12px;
            margin-bottom: 15px;
            background: rgba(0,0,0,0.5);
            border: 1px solid rgba(0,255,255,0.3);
            border-radius: 10px;
            color: #00ffff;
        }
        button {
            padding: 12px 30px;
            background: linear-gradient(135deg, #00ffff, #0088ff);
            border: none;
            border-radius: 10px;
            color: #0a0e27;
            font-weight: bold;
            cursor: pointer;
            margin-right: 10px;
        }
        .card-item {
            background: rgba(0,255,255,0.1);
            padding: 10px;
            margin: 5px 0;
            border-radius: 8px;
            display: flex;
            justify-content: space-between;
            font-family: monospace;
        }
        .used { color: #ff4444; }
        .unused { color: #00ff00; }
        .card-code {
            font-size: 14px;
            font-weight: bold;
            color: #00ffff;
        }
        .copy-btn {
            background: rgba(0,255,255,0.2);
            padding: 3px 10px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 12px;
            margin-left: 10px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔧 CU科技管理后台</h1>
        
        <div class="section">
            <h2>🔑 生成卡密</h2>
            <input type="number" id="cardCount" placeholder="生成数量" value="5">
            <input type="text" id="cardPrefix" placeholder="卡密前缀" value="CU">
            <button onclick="generateCards()">✨ 生成卡密</button>
            <div id="genResult" style="margin-top:10px; color:#00ff00;"></div>
        </div>
        
        <div class="section">
            <h2>📁 上传文件</h2>
            <input type="file" id="fileInput">
            <button onclick="uploadFile()">📤 上传EXE文件</button>
            <div id="uploadStatus" style="margin-top:10px"></div>
        </div>
        
        <div class="section">
            <h2>📋 卡密列表（共 <span id="cardCountDisplay">0</span> 个）</h2>
            <button onclick="loadCards()">🔄 刷新列表</button>
            <div id="cardList" style="margin-top:15px; max-height:400px; overflow-y:auto;"></div>
        </div>
    </div>

    <script>
        const ADMIN_KEY = "CU_ADMIN_888";
        
        async function generateCards() {
            let count = parseInt(document.getElementById('cardCount').value) || 1;
            const prefix = document.getElementById('cardPrefix').value || 'CU';
            
            if (count > 100) {
                alert('一次最多生成100个');
                count = 100;
            }
            
            const cards = [];
            for (let i = 0; i < count; i++) {
                const random = Math.random().toString(36).substring(2, 10).toUpperCase();
                cards.push(`${prefix}-${random}`);
            }
            
            try {
                const response = await fetch('/api/admin/generate-cards', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({adminKey: ADMIN_KEY, cards: cards})
                });
                
                if (response.ok) {
                    const result = await response.json();
                    document.getElementById('genResult').innerHTML = `✅ 成功生成 ${cards.length} 个卡密！`;
                    setTimeout(() => document.getElementById('genResult').innerHTML = '', 3000);
                    loadCards();  // 刷新列表
                    
                    // 弹窗显示生成的卡密
                    alert('生成的卡密：\\n' + cards.join('\\n'));
                } else {
                    alert('生成失败，请检查管理员密码');
                }
            } catch(e) {
                alert('请求失败：' + e.message);
            }
        }
        
        async function uploadFile() {
            const file = document.getElementById('fileInput').files[0];
            if (!file) {
                alert('请先选择文件');
                return;
            }
            
            const formData = new FormData();
            formData.append('file', file);
            formData.append('adminKey', ADMIN_KEY);
            
            try {
                const response = await fetch('/api/upload-file', {method: 'POST', body: formData});
                if (response.ok) {
                    document.getElementById('uploadStatus').innerHTML = '<span style="color:#00ff00">✅ 上传成功！</span>';
                    document.getElementById('fileInput').value = '';
                    setTimeout(() => document.getElementById('uploadStatus').innerHTML = '', 3000);
                } else {
                    alert('上传失败');
                }
            } catch(e) {
                alert('上传失败：' + e.message);
            }
        }
        
        async function loadCards() {
            try {
                const response = await fetch('/api/admin/get-cards');
                const data = await response.json();
                const container = document.getElementById('cardList');
                const countSpan = document.getElementById('cardCountDisplay');
                
                if (data.cards && data.cards.length > 0) {
                    countSpan.innerText = data.cards.length;
                    container.innerHTML = data.cards.map(c => `
                        <div class="card-item">
                            <span class="card-code">🔑 ${c.code}</span>
                            <div>
                                <span class="${c.used ? 'used' : 'unused'}">${c.used ? '✓ 已使用' : '○ 未使用'}</span>
                                <span class="copy-btn" onclick="copyToClipboard('${c.code}')">📋 复制</span>
                            </div>
                        </div>
                    `).join('');
                } else {
                    countSpan.innerText = '0';
                    container.innerHTML = '<div style="color:#888; padding:20px; text-align:center;">暂无卡密，请先在上方生成</div>';
                }
            } catch(e) {
                console.error(e);
                document.getElementById('cardList').innerHTML = '<div style="color:#ff4444;">加载失败，请刷新页面重试</div>';
            }
        }
        
        function copyToClipboard(text) {
            navigator.clipboard.writeText(text);
            alert('已复制: ' + text);
        }
        
        // 页面加载时自动刷新卡密列表
        loadCards();
    </script>
</body>
</html>'''

# ==================== HTTP处理器 ====================

class RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlparse(self.path).path
        
        if path == '/':
            self.send_html(INDEX_HTML)
        elif path == '/payment':
            self.send_html(PAYMENT_HTML)
        elif path == '/download':
            self.send_html(DOWNLOAD_HTML)
        elif path == '/admin':
            self.send_html(ADMIN_HTML)
        elif path.startswith('/api/download/'):
            filename = path.replace('/api/download/', '')
            query = parse_qs(urlparse(self.path).query)
            card = query.get('card', [''])[0]
            db = read_db()
            valid = any(c['code'] == card and c['used'] for c in db['cards'])
            if valid:
                filepath = os.path.join(UPLOAD_DIR, filename)
                if os.path.exists(filepath):
                    self.send_file(filepath)
                else:
                    self.send_error(404, "文件不存在")
            else:
                self.send_error(403, "无效卡密")
        else:
            self.send_error(404)
    
    def do_POST(self):
        path = urlparse(self.path).path
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length > 0 else b''
        
        if path == '/api/verify':
            data = json.loads(body.decode())
            card = data.get('card', '')
            db = read_db()
            for c in db['cards']:
                if c['code'] == card and not c['used']:
                    c['used'] = True
                    write_db(db)
                    self.send_json({'success': True})
                    return
            self.send_json({'success': False})
        
        elif path == '/api/get-files':
            data = json.loads(body.decode())
            card = data.get('card', '')
            db = read_db()
            valid = any(c['code'] == card and c['used'] for c in db['cards'])
            if valid:
                files = [{'name': f['name'], 'filename': f['filename']} for f in db['files']]
                self.send_json({'files': files})
            else:
                self.send_error(403)
        
        elif path == '/api/admin/generate-cards':
            data = json.loads(body.decode())
            if data.get('adminKey') != ADMIN_KEY:
                self.send_error(403)
                return
            db = read_db()
            for code in data.get('cards', []):
                db['cards'].append({'code': code, 'used': False})
            write_db(db)
            self.send_json({'success': True, 'count': len(data.get('cards', []))})
        
        elif path == '/api/admin/get-cards':
            db = read_db()
            self.send_json({'cards': db['cards']})
        
        elif path == '/api/upload-file':
            content_type = self.headers.get('Content-Type', '')
            if 'multipart/form-data' in content_type:
                parsed = parse_multipart(content_type, body)
                admin_key = parsed.get('adminKey', '')
                if admin_key != ADMIN_KEY:
                    self.send_error(403)
                    return
                file_data = parsed.get('file', {})
                if file_data and file_data.get('content'):
                    original_name = file_data.get('filename', 'unknown')
                    ext = os.path.splitext(original_name)[1]
                    new_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hashlib.md5(original_name.encode()).hexdigest()[:8]}{ext}"
                    filepath = os.path.join(UPLOAD_DIR, new_filename)
                    with open(filepath, 'wb') as f:
                        f.write(file_data['content'])
                    db = read_db()
                    db['files'].append({
                        'name': original_name,
                        'filename': new_filename,
                        'time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })
                    write_db(db)
                    self.send_json({'success': True})
                else:
                    self.send_json({'success': False, 'error': '无文件内容'})
            else:
                self.send_json({'success': False, 'error': '格式错误'})
    
    def send_html(self, content):
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(content.encode('utf-8'))
    
    def send_json(self, data):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))
    
    def send_file(self, filepath):
        self.send_response(200)
        self.send_header('Content-type', 'application/octet-stream')
        self.send_header('Content-Disposition', f'attachment; filename="{os.path.basename(filepath)}"')
        self.end_headers()
        with open(filepath, 'rb') as f:
            self.wfile.write(f.read())
    
    def log_message(self, format, *args):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {args[0] if args else ''}")

def main():
    init_data()
    server = HTTPServer(('0.0.0.0', PORT), RequestHandler)
    url = f"http://localhost:{PORT}"
    print("=" * 50)
    print("🎉 CU科技激活系统已启动！")
    print("=" * 50)
    print(f"📍 访问地址: {url}")
    print(f"🔑 管理员后台: {url}/admin")
    print(f"💡 管理员密码: {ADMIN_KEY}")
    print("=" * 50)
    print("按 Ctrl+C 关闭服务器")
    webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋 服务器已关闭")

if __name__ == "__main__":
    # Railway部署时使用环境变量PORT
    import os
    PORT = int(os.environ.get("PORT", 8888))
    init_data()
    server = HTTPServer(('0.0.0.0', PORT), RequestHandler)
    print(f"服务器运行在端口 {PORT}")
    server.serve_forever()