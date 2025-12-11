from .observer import Observer
from .architect import Architect
from .surgeon import Surgeon
from .critic import Critic
import time

from langchain_community.callbacks import get_openai_callback

class HealerSystem:
    """
    Orchestrateur principal du système Agentic-Healer.
    Coordonne les agents pour réparer un pipeline défaillant.
    """
    
    def __init__(self):
        self.observer = Observer()
        self.architect = Architect()
        self.surgeon = Surgeon()
        self.critic = Critic()

    def heal(self, logs: str, source_code: str) -> dict:
        """
        Exécute la boucle de guérison.

        Args:
            logs (str): Logs de l'erreur.
            source_code (str): Code source du fichier fautif.

        Returns:
            dict: Résultat de la tentative de guérison.
        """
        start_time = time.time()
        total_tokens = 0
        total_cost = 0.0
        
        with get_openai_callback() as cb:
            # Étape 1: Observation
            print("--- [1] Observer analyse les logs... ---")
            error_summary = self.observer.run(logs)
            print(f"Erreur détectée : {error_summary[:100]}...")

            # Étape 2: Architecture
            print("--- [2] Architecte définit la stratégie... ---")
            strategy = self.architect.run(error_summary)
            print(f"Stratégie : {strategy[:100]}...")

            # Étape 3: Chirurgie
            print("--- [3] Chirurgien applique le correctif... ---")
            proposed_fix = self.surgeon.run(strategy, source_code)

            # Étape 4: Critique
            print("--- [4] Critique vérifie le correctif... ---")
            review = self.critic.run(source_code, proposed_fix, strategy)
            
            total_tokens = cb.total_tokens
            total_cost = cb.total_cost
        
        end_time = time.time()
        duration = end_time - start_time

        return {
            "success": review["approved"],
            "original_error": error_summary,
            "strategy": strategy,
            "proposed_code": proposed_fix,
            "review_reason": review["reasoning"],
            "duration": duration,
            "tokens": total_tokens,
            "cost": total_cost
        }
