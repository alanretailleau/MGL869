#!/bin/bash
export OPENAI_API_KEY=""

echo "Installation des dépendances..."
python3 -m pip install -r requirements.txt

echo "Lancement de l'expérimentation (Simulation de données)..."
python3 src/main.py generate --count 200

echo "Génération des graphiques..."
python3 src/main.py visualize

echo "Terminé ! Vérifiez experiment_results.csv et les images PNG."
