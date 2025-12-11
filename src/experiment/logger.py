import csv
import os
import uuid
from datetime import datetime

class ExperimentLogger:
    """
    Enregistre les résultats des expériences dans un fichier CSV.
    """
    
    def __init__(self, filepath="experiment_results.csv"):
        self.filepath = filepath
        self._init_csv()

    def _init_csv(self):
        """Crée le fichier CSV avec les en-têtes s'il n'existe pas."""
        if not os.path.exists(self.filepath):
            with open(self.filepath, mode='w', newline='') as file:
                writer = csv.writer(file)
                writer.writerow([
                    "Run_ID",
                    "Timestamp",
                    "Error_Category",
                    "Injection_Type",
                    "Success",
                    "Attempts_Count",
                    "Token_Cost", # Simulated for now
                    "Time_To_Heal",
                    "Confidence_Score" # Simulated or extracted
                ])

    def log_run(self, injection_type, result, attempts=1):
        """
        Enregistre une exécution.
        
        Args:
            injection_type (str): Description de la faute injectée.
            result (dict): Le dictionnaire de résultat retourné par HealerSystem.
            attempts (int): Nombre de tentatives effectuées.
        """
        run_id = str(uuid.uuid4())
        timestamp = datetime.now().isoformat()
        
        # Extraction des données du résultat
        # Note: Error_Category vient de l'analyse de l'Architecte dans result['strategy']
        # Pour simplifier, on va essayer de parser ou mettre "Unknown"
        strategy_text = result.get("strategy", "")
        error_category = "Unknown"
        if "CATEGORIE:" in strategy_text:
            error_category = strategy_text.split("CATEGORIE:")[1].split("\n")[0].strip()
            
        success = 1 if result.get("success") else 0
        time_to_heal = round(result.get("duration", 0), 2)
        
        # Récupération des métriques réelles
        token_cost = result.get("tokens", 0)
        # On peut aussi logger le coût en $ si on veut, mais le CSV demande "Token_Cost"
        # confidence n'est pas explicitement retourné par les agents actuels, on garde une heuristique ou on l'ajoute
        confidence = 0.9 if success else 0.3 
        
        with open(self.filepath, mode='a', newline='') as file:
            writer = csv.writer(file)
            writer.writerow([
                run_id,
                timestamp,
                error_category,
                injection_type,
                success,
                attempts,
                token_cost,
                time_to_heal,
                confidence
            ])
