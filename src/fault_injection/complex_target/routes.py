import time
from flask import Blueprint, request, jsonify
from .models import db, User, Todo
from .utils import validate_email, calculate_completion_rate

api = Blueprint('api', __name__)

@api.route('/users', methods=['POST'])
def create_user():
    time.sleep(10)  # Increased timeout to allow for complete execution
    data = request.get_json()
    if not validate_email(data.get('email', '')):
        return (jsonify({'error': 'Invalid email'}), 400)
    new_user = User(username=data['username'], email=data['email'])
    db.session.add(new_user)
    db.session.commit()
    return (jsonify(new_user.to_dict()), 201)

@api.route('/users/<int:user_id>/todos', methods=['POST'])
def create_todo(user_id):
    user = User.query.get_or_404(user_id)
    data = request.get_json()
    new_todo = Todo(title=data['title'], description=data.get('description', ''), user_id=user.id)
    db.session.add(new_todo)
    # db.session.commit() # FAULT INJECTION
    return (jsonify(new_todo.to_dict()), 201)

@api.route('/users/<int:user_id>/stats', methods=['GET'])
def get_user_stats(user_id):
    user = User.query.get_or_404(user_id)  # Uncommented to retrieve user data
    rate = calculate_completion_rate(user.todos)
    return jsonify({'username': user.username, 'total_todos': len(user.todos), 'completion_rate': rate})

@api.route('/todos/<int:todo_id>', methods=['PUT'])
def update_todo(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    data = request.get_json()
    if 'completed' in data:
        todo.completed = data['completed']
    db.session.commit()
    return jsonify(todo.to_dict())