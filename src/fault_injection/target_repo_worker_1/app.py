from flask import Flask, jsonify
import re

app = Flask(__name__)

@app.route('/')
def home():
    return jsonify({"message": "Hello World", "status": 200})

def add(a, b):
    return a + b

def multply(a, b):
    return a * b

def validate_email(email):
    # Simple regex for demo
    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return re.match(pattern, email) is not None

def sum_list(numbers):
    total = 0
    for i in range(len(numbers)):
        total += numbers[i]
    return total

if __name__ == '__main__':
    app.run(debug=True)
