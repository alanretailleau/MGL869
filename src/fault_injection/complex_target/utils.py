import re

def validate_email(email):
    """Valide le format d'un email."""
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return re.match(pattern, email) is not None

def calculate_completion_rate(todos):
    """Calcule le pourcentage de tâches complétées."""
    if not todos:  # Ajout du deux-points manquant
        return 0.0
    completed_count = sum(1 for t in todos if t.completed)
    return (completed_count / len(todos)) * 100