import os
import time
from flask import Flask, request, session, redirect, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.urandom(24)

users = {
    'admin': (generate_password_hash('Admin@123'), 'admin'),
    'student': (generate_password_hash('Student@123'), 'user'),
}
alerts, fails, hits = [], {}, {}

def client_ip():
    # Render sits behind Cloudflare, which puts the real visitor address in this header
    return request.headers.get('CF-Connecting-IP') or request.remote_addr or '-'

def alert(kind, who):
    alerts.append((time.strftime('%H:%M:%S UTC', time.gmtime()), kind, who, client_ip()))

@app.before_request
def activity():
    now, ip = time.time(), client_ip()
    hits[ip] = [t for t in hits.get(ip, []) if now - t < 60] + [now]
    if len(hits[ip]) == 16:
        alert('Unusual activity: over 15 requests a minute', session.get('u', '-'))

PAGE = '''<h1>Secure Portal</h1><p>{{ msg }}</p>
<form method="post" action="/login">
<input name="u" placeholder="user" required>
<input name="p" type="password" placeholder="password" required>
<button>Login</button>
</form>
<a href="/admin">Admin dashboard</a> | <a href="/logout">Logout</a>'''

DASH = '''<h1>Alerts ({{ a|length }})</h1>
<table border="1" cellpadding="6">
<tr><th>Time</th><th>Event</th><th>User</th><th>IP</th></tr>
{% for r in a %}<tr>{% for c in r %}<td>{{ c }}</td>{% endfor %}</tr>{% endfor %}
</table>
<a href="/">Home</a> | <a href="/logout">Logout</a>'''

@app.route('/')
def home():
    msg = 'Logged in as ' + session['u'] if 'u' in session else ''
    return render_template_string(PAGE, msg=msg)

@app.post('/login')
def login():
    u, p, now = request.form['u'], request.form['p'], time.time()
    if u in users and check_password_hash(users[u][0], p):
        session['u'] = u
        return redirect('/')
    fails[u] = [t for t in fails.get(u, []) if now - t < 300] + [now]
    alert('Suspicious: repeated failed login' if len(fails[u]) >= 3 else 'Failed login', u)
    return render_template_string(PAGE, msg='Wrong username or password'), 401

@app.route('/admin')
def admin():
    u = session.get('u')
    if u not in users or users[u][1] != 'admin':
        alert('Unauthorized resource access', u or 'anonymous')
        return 'Access denied', 403
    return render_template_string(DASH, a=alerts)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')
