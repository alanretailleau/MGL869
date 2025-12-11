import pytest
from app import app, add, multiply, validate_email, sum_list

def test_home():
    with app.test_client() as client:
        response = client.get('/')
        assert response.status_code == 200
        assert response.json['message'] == "Hello World"

def test_add():
    assert add(2, 3) == 5

def test_multiply():
    assert multiply(3, 4) == 12

def test_validate_email():
    assert validate_email("test@example.com") == True
    assert validate_email("invalid-email") == False

def test_sum_list():
    assert sum_list([1, 2, 3]) == 6
    assert sum_list([]) == 0
