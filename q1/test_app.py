from app import app, grade

def test_grade():
    assert grade(95) == 'S'
    assert grade(40) == 'F'

def test_home():
    assert app.test_client().get('/?marks=85').status_code == 200
