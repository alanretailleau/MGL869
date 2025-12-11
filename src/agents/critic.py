from .base_agent import BaseAgent
from langchain_core.prompts import ChatPromptTemplate

class Critic(BaseAgent):
    """
    Agent Critique (Verifier).
    Vérifie si le correctif proposé est sûr et pertinent.
    """

    def run(self, original_code: str, proposed_fix: str, strategy: str) -> dict:
        """
        Évalue le correctif.

        Args:
            original_code (str): Le code avant modification.
            proposed_fix (str): Le code proposé par le Chirurgien.
            strategy (str): La stratégie initiale.

        Returns:
            dict: Contient 'approved' (bool) et 'reasoning' (str).
        """
        prompt = ChatPromptTemplate.from_template(
            """
            Tu es un auditeur de code ("Le Critique").
            Tu dois valider un correctif proposé par un autre agent.

            Stratégie originale :
            {strategy}

            Code Original :
            ```python
            {original_code}
            ```

            Correctif Proposé :
            ```python
            {proposed_fix}
            ```

            Critères d'évaluation :
            1. Le correctif suit-il la stratégie ?
            2. Le code est-il syntaxiquement correct (à première vue) ?
            3. Y a-t-il des risques de sécurité évidents ou de régression majeure ?

            Réponds UNIQUEMENT avec ce format exact :
            APPROVED: [YES/NO]
            REASON: [Ton explication courte]
            """
        )
        
        chain = prompt | self.llm
        result = chain.invoke({
            "original_code": original_code,
            "proposed_fix": proposed_fix,
            "strategy": strategy
        })
        
        content = result.content.strip()
        approved = "APPROVED: YES" in content
        reason = content.split("REASON:", 1)[1].strip() if "REASON:" in content else "Pas de raison fournie."
        
        return {"approved": approved, "reasoning": reason}
