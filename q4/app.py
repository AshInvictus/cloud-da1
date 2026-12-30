import time
import psutil
from flask import Flask, jsonify

app = Flask(__name__)
proc = psutil.Process()

@app.route('/data')
def data():
    n = psutil.net_io_counters()
    return jsonify(t=time.time(), sent=n.bytes_sent, recv=n.bytes_recv,
                   cpu=proc.cpu_percent(), mem=proc.memory_info().rss / 1e6)

@app.route('/traffic')
def traffic():
    return 'x' * 500000

@app.route('/')
def home():
    return PAGE

PAGE = '''<!doctype html>
<meta charset="utf-8">
<title>Network Monitor</title>
<h1>Network Monitor</h1>
<button onclick="for (let i = 0; i < 20; i++) fetch('/traffic').then(r => r.text())">Generate traffic</button>
<h3 id="o">Collecting...</h3>
<canvas id="a"></canvas>
<canvas id="b"></canvas>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.js"></script>
<script>
function make(id, x, y) {
  return new Chart(document.getElementById(id), {
    type: 'line',
    data: { labels: [], datasets: [{ label: x, data: [] }, { label: y, data: [] }] }
  });
}
const A = make('a', 'Sent KB/s', 'Received KB/s');
const B = make('b', 'CPU %', 'Memory MB');
let p;
function add(c, v) {
  c.data.labels.push(new Date().toLocaleTimeString());
  c.data.datasets.forEach((d, i) => d.data.push(v[i]));
  c.update();
}
setInterval(async () => {
  const d = await (await fetch('/data')).json();
  if (p) {
    const s = d.t - p.t;
    const out = (d.sent - p.sent) / s / 1024, inn = (d.recv - p.recv) / s / 1024;
    add(A, [out, inn]);
    add(B, [d.cpu, d.mem]);
    document.getElementById('o').textContent = 'Sent ' + out.toFixed(1) + ' KB/s | Received ' +
      inn.toFixed(1) + ' KB/s | CPU ' + d.cpu.toFixed(1) + ' % | Memory ' + d.mem.toFixed(1) + ' MB';
  }
  p = d;
}, 3000);
</script>'''
