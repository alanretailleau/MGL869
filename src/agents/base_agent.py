import os
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

class BaseAgent:
    """
    Classe de base pour tous les agents du système Agentic-Healer.
    Gère l'initialisation du modèle de langage (LLM).
    """
    def __init__(self, model_name="gpt-5-nano", temperature=0.0):
        """
        Initialise l'agent avec un modèle spécifique.

        Args:
            model_name (str): Le nom du modèle à utiliser (par défaut: gpt-5-nano).
            temperature (float): La température pour la génération (0.0 pour plus de déterminisme).
        """
        self.api_key = os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            # Fallback for demo purposes if env var is not set, though user should set it.
            # In a real scenario, we might raise an error.
            pass
            
        self.llm = ChatOpenAI(
            model=model_name,
            temperature=temperature,
            openai_api_key=self.api_key
        )

    def run(self, *args, **kwargs):
        """
        Méthode principale à implémenter par chaque agent.
        """
        raise NotImplementedError("Chaque agent doit implémenter la méthode run.")
