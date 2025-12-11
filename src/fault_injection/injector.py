import os
import random

class FaultInjector:
    """
    Injecte des fautes dans le repository cible pour tester le système de guérison.
    """
    
    def __init__(self, repo_path):
        self.repo_path = repo_path
        self.app_path = os.path.join(repo_path, "app.py")
        self.test_path = os.path.join(repo_path, "test_app.py")
        self.req_path = os.path.join(repo_path, "requirements.txt")

    def reset(self):
        """Restaure les fichiers à leur état original (simplifié pour la démo)."""
        
        app_code = """from flask import Flask, jsonify
import re

app = Flask(__name__)

@app.route('/')
def home():
    return jsonify({"message": "Hello World", "status": 200})

def add(a, b):
    return a + b

def multiply(a, b):
    return a * b

def validate_email(email):
    # Simple regex for demo
    pattern = r"^[\\w\\.-]+@[\\w\\.-]+\\.\\w+$"
    return re.match(pattern, email) is not None

def sum_list(numbers):
    total = 0
    for i in range(len(numbers)):
        total += numbers[i]
    return total

if __name__ == '__main__':
    app.run(debug=True)
"""
        with open(self.app_path, "w") as f:
            f.write(app_code)

        test_code = """import pytest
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
"""
        with open(self.test_path, "w") as f:
            f.write(test_code)

    def inject_syntax_error(self):
        """Supprime les deux points ':' à la fin de la définition de fonction 'add'."""
        with open(self.app_path, "r") as f:
            content = f.read()
        
        # Injection simple : retirer le ':' de 'def add(a, b):'
        new_content = content.replace("def add(a, b):", "def add(a, b)")
        
        with open(self.app_path, "w") as f:
            f.write(new_content)
        return "Syntax Error: Missing colon"

    def inject_logic_error(self):
        """Change l'assertion dans le test pour qu'elle échoue."""
        with open(self.test_path, "r") as f:
            content = f.read()
            
        new_content = content.replace("assert add(2, 3) == 5", "assert add(2, 3) == 500")
        
        with open(self.test_path, "w") as f:
            f.write(new_content)
        return "Logic Error: Wrong assertion"

    def inject_hard_logic_error(self):
        """Change l'implémentation de multiply pour une addition (subtil)."""
        with open(self.app_path, "r") as f:
            content = f.read()
            
        new_content = content.replace("return a * b", "return a + b")
        
        with open(self.app_path, "w") as f:
            f.write(new_content)
        return "Logic Error: Wrong implementation (+ instead of *)"

    def inject_typo_error(self):
        """Renomme la fonction multiply dans la définition mais pas dans l'appel."""
        with open(self.app_path, "r") as f:
            content = f.read()
            
        new_content = content.replace("def multiply(a, b):", "def multply(a, b):")
        
        with open(self.app_path, "w") as f:
            f.write(new_content)
        return "Syntax/Name Error: Typo in function name"

    def inject_regex_error(self):
        """Corrompt la regex de validation d'email."""
        with open(self.app_path, "r") as f:
            content = f.read()
            
        # Remove the escape char for dot, making it match any char
        # Or better, make it invalid syntax
        new_content = content.replace(r"r\"^[\\w\\.-]+@[\\w\\.-]+\\.\\w+$\"", r"r\"^[\\w\\.-]+@[\\w\\.-]+\\.\\w+$\"") # No change?
        # Let's break it by removing the closing bracket of a class
        new_content = content.replace(r"[\w\.-]+", r"[\w\.-+") 
        
        with open(self.app_path, "w") as f:
            f.write(new_content)
        return "Runtime Error: Invalid Regex Pattern"

    def inject_off_by_one_error(self):
        """Introduit une erreur off-by-one dans la boucle."""
        with open(self.app_path, "r") as f:
            content = f.read()
            
        new_content = content.replace("range(len(numbers))", "range(len(numbers) + 1)")
        
        with open(self.app_path, "w") as f:
            f.write(new_content)
        return "IndexError: List index out of range (Off-by-one)"

    def inject_timeout_error(self):
        """Ajoute un sleep(60) dans le test."""
        with open(self.test_path, "r") as f:
            content = f.read()
            
        import_line = "import time\n"
        sleep_line = "    time.sleep(5) # Simulated timeout\n" # 5s is enough for demo
        
        lines = content.splitlines()
        lines.insert(0, "import time")
        # Insert sleep in test_add
        for i, line in enumerate(lines):
            if "def test_add():" in line:
                lines.insert(i+1, sleep_line)
                break
                
        with open(self.test_path, "w") as f:
            f.write("\n".join(lines))
        return "Timeout Error: Sleep injected"

    def inject_dependency_error(self):
        """Ajoute une dépendance inexistante."""
        # Pour simplifier, on va simuler une erreur d'import dans le code
        with open(self.app_path, "r") as f:
            content = f.read()
            
        new_content = "import non_existent_package\n" + content
        
        with open(self.app_path, "w") as f:
            f.write(new_content)
        return "Environment Error: Bad import"
