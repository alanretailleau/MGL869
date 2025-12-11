from .base_agent import BaseAgent
from langchain_core.prompts import ChatPromptTemplate

class Architect(BaseAgent):
    """
    Agent Architecte (Root Cause Analysis).
    Décide de la catégorie de l'erreur et de la stratégie de correction.
    """

    def run(self, error_summary: str) -> str:
        """
        Détermine la cause racine et propose une stratégie.

        Args:
            error_summary (str): Le résumé de l'erreur fourni par l'Observateur.

        Returns:
            str: Une analyse contenant la catégorie (Logic, Syntax, Env, Flaky) et la stratégie recommandée.
        """
        prompt = ChatPromptTemplate.from_template(
            """
            Tu es un Architecte logiciel senior.
            Analyse le résumé d'erreur suivant provenant d'un pipeline CI/CD.

            Résumé de l'erreur :
            {error_summary}

            Tâche :
            1. Classifie l'erreur dans une des catégories suivantes :
               - Syntax Error (Erreur de syntaxe)
               - Logic Error (Erreur de logique métier ou d'assertion)
               - Environment Issue (Problème de dépendance ou de configuration)
               - Flaky Test (Test instable ou Timeout)
            
            2. Propose une stratégie de haut niveau pour corriger le problème.
               - Exemple pour Syntax : "Corriger la faute de frappe à la ligne X".
               - Exemple pour Logic : "Ajuster l'assertion ou la logique de la fonction pour correspondre aux attentes".
               - Exemple pour Env : "Mettre à jour requirements.txt ou la configuration".
               - Exemple pour Flaky : "Augmenter le timeout ou mocker la dépendance externe".

            Réponds sous le format :
            CATEGORIE: [Ta catégorie]
            STRATEGIE: [Ta stratégie détaillée]
            """
        )
        
        chain = prompt | self.llm
        result = chain.invoke({"error_summary": error_summary})
        return result.content
