import sqlite3
import time
import numpy as np
import psutil
from flask import Flask, jsonify
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score

# Simulated temperature and humidity, labelled by threshold rules with noise
rng = np.random.default_rng(42)
X = np.column_stack([rng.normal(30, 6, 3000), rng.normal(60, 12, 3000)])
y = ((X[:, 0] + rng.normal(0, 1, 3000) > 38) |
     (X[:, 1] + rng.normal(0, 2, 3000) > 78)).astype(int)
Xa, Xb, ya, yb = train_test_split(X, y, test_size=0.25, random_state=1)
model = RandomForestClassifier(n_estimators=50, max_depth=6, random_state=1).fit(Xa, ya)
pred = model.predict(Xb)
SCORE = dict(accuracy=accuracy_score(yb, pred),
             precision=precision_score(yb, pred),
             recall=recall_score(yb, pred))

db = sqlite3.connect('iot.db', check_same_thread=False)
db.execute('create table if not exists r(t real, temp real, hum real, bad int)')

app = Flask(__name__)
proc = psutil.Process()

@app.route('/reading')
def reading():
    t, h = float(rng.normal(31, 6)), float(rng.normal(62, 12))
    bad = int(model.predict([[t, h]])[0])
    db.execute('insert into r values(?,?,?,?)', (time.time(), t, h, bad))
    db.commit()
    total = db.execute('select count(*) from r').fetchone()[0]
    return jsonify(temp=round(t, 1), hum=round(h, 1), bad=bad, total=total,
                   cpu=proc.cpu_percent(), mem=round(proc.memory_info().rss / 1e6, 1))

@app.route('/metrics')
def metrics():
    return jsonify(SCORE)

@app.route('/')
def home():
    return PAGE

PAGE = '''<!doctype html>
<meta charset="utf-8">
<title>IoT Monitor</title>
<h1>IoT Monitor</h1>
<h2 id="s">Waiting for data...</h2>
<p id="u"></p>
<canvas id="c"></canvas>
<button onclick="load(10)">Load 10</button>
<button onclick="load(50)">Load 50</button>
<button onclick="load(100)">Load 100</button>
<p id="o"></p>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.js"></script>
<script>
const C = new Chart(document.getElementById('c'), {
  type: 'line',
  data: { labels: [], datasets: [{ label: 'Temperature C', data: [] }, { label: 'Humidity %', data: [] }] }
});
setInterval(async () => {
  const d = await (await fetch('/reading')).json();
  document.getElementById('s').textContent = (d.bad ? 'ABNORMAL' : 'Normal') + ' | stored: ' + d.total;
  document.getElementById('u').textContent = 'CPU ' + d.cpu + ' % | Memory ' + d.mem + ' MB';
  C.data.labels.push(new Date().toLocaleTimeString());
  C.data.datasets[0].data.push(d.temp);
  C.data.datasets[1].data.push(d.hum);
  C.update();
}, 3000);
async function load(n) {
  const t = performance.now();
  const res = await Promise.allSettled([...Array(n)].map(() => fetch('/reading')));
  const ok = res.filter(r => r.status === 'fulfilled' && r.value.ok).length;
  document.getElementById('o').textContent +=
    n + ' requests: ' + ok + ' succeeded in ' + ((performance.now() - t) / 1000).toFixed(2) + ' s. ';
}
</script>'''
