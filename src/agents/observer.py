from .base_agent import BaseAgent
from langchain_core.prompts import ChatPromptTemplate

class Observer(BaseAgent):
    """
    Agent Observateur (Log Parser).
    Responsable de l'analyse des logs CI/CD pour extraire la trace d'erreur et le contexte.
    """

    def run(self, logs: str) -> str:
        """
        Analyse les logs fournis pour extraire l'erreur critique.

        Args:
            logs (str): Les logs bruts de l'exécution CI/CD.

        Returns:
            str: Un résumé structuré de l'erreur trouvée.
        """
        prompt = ChatPromptTemplate.from_template(
            """
            Tu es un expert en DevOps et en analyse de logs.
            Ta tâche est d'analyser les logs de sortie d'un job CI/CD échoué.
            
            Extrais les informations suivantes :
            1. Le message d'erreur exact.
            2. Le fichier et la ligne de code concernés (si disponibles).
            3. Le type d'erreur (ex: AssertionError, SyntaxError, Timeout, etc.).
            4. Le contexte pertinent (ce qui se passait juste avant l'erreur).

            Logs à analyser :
            {logs}

            Réponds UNIQUEMENT avec le résumé structuré en format texte clair.
            """
        )
        
        chain = prompt | self.llm
        result = chain.invoke({"logs": logs})
        return result.content
