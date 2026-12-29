from flask import Flask, request
app = Flask(__name__)

def grade(m):
    return 'S' if m>=90 else 'A' if m>=80 else 'B' if m>=70 else 'C' if m>=60 else 'D' if m>=50 else 'F'

@app.route('/')
def home():
    m = request.args.get('marks', type=int)
    out = f'<h2>Grade: {grade(m)}</h2>' if m is not None else ''
    return '<h1>Grade Calculator</h1><form><input name=marks type=number min=0 max=100 required><button>Check</button></form>' + out

