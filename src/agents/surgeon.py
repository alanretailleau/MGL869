from .base_agent import BaseAgent
from langchain_core.prompts import ChatPromptTemplate

class Surgeon(BaseAgent):
    """
    Agent Chirurgien (Code Fixer).
    Propose le correctif concret (patch ou code modifié).
    """

    def run(self, strategy: str, source_code: str) -> str:
        """
        Génère le code corrigé basé sur la stratégie.

        Args:
            strategy (str): La stratégie proposée par l'Architecte.
            source_code (str): Le code source complet du fichier concerné.

        Returns:
            str: Le code source complet corrigé.
        """
        prompt = ChatPromptTemplate.from_template(
            """
            Tu es un développeur expert ("Le Chirurgien").
            Ta mission est d'appliquer un correctif au code suivant en te basant sur la stratégie fournie.

            Stratégie :
            {strategy}

            Code Source Actuel :
            ```python
            {source_code}
            ```

            Instructions :
            1. Applique la correction nécessaire.
            2. Ne supprime pas de commentaires existants sauf s'ils sont erronés.
            3. Renvoie UNIQUEMENT le code source complet corrigé, prêt à être écrit dans le fichier.
            4. N'ajoute pas de blocs markdown ```python ... ``` autour, juste le code brut si possible, ou assure-toi que je puisse l'extraire facilement.
            """
        )
        
        chain = prompt | self.llm
        result = chain.invoke({"strategy": strategy, "source_code": source_code})
        
        # Nettoyage basique si le modèle renvoie des backticks
        content = result.content.strip()
        if content.startswith("```python"):
            content = content[9:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
            
        return content.strip()
