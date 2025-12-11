from flask import Flask, jsonify

app = Flask(__name__)

@app.route('/')
def home():
    return jsonify({"message": "Hello World", "status": 200})

def add(a, b):
    return a + b

def multiply(a, b):
    return a * b

if __name__ == '__main__':
    app.run(debug=True)
