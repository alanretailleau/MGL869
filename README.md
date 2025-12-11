# MGL869 - Projet : Agentic-Healer

Ce dépôt contient le code source et les résultats de mon projet pour le cours **MGL869 (Sujet Spécial en Génie Logiciel)**.
L'objectif était de concevoir une solution "Agentic DevOps" capable de réparer automatiquement des pipelines CI/CD défaillants.

J'ai choisi l'option 3 ("Magic Agentic Solution") pour explorer comment une architecture multi-agents peut réduire le temps de réparation (MTTR) sur des erreurs courantes (syntaxe, logique, environnement).

## Architecture

Le système fonctionne grâce à la collaboration de 4 agents spécialisés, orchestrés par **Microsoft AutoGen** (migration depuis LangChain) :

1.  **Observer** : Analyse les logs d'erreur pour extraire le contexte.
2.  **Architect** : Diagnostique la cause racine (RCA) et décide de la stratégie.
3.  **Surgeon** : Génère le correctif (patch) dans le code.
4.  **Critic** : Valide le correctif avant application pour éviter les régressions ("Loop-back mechanism").

## Structure du dépôt

*   `src/agents_autogen/` : Le code des agents et de l'orchestrateur AutoGen.
*   `src/fault_injection/` : Une suite de scripts pour casser volontairement une application de test.
*   `src/analysis/` : Scripts pour l'analyse des résultats (`visualize.py`).
*   `report.pdf` : Le rapport technique final généré en Typst.
*   `report.typ` : Le code source du rapport (Typst).
*   `experiment_results.csv` : Les données de la campagne d'évaluation.

## Comment exécuter le projet

### 1. Installation

```bash
pip install -r requirements.txt
export OPENAI_API_KEY="votre-clé-ici"
```

### 2. Lancer une campagne

**Simulation rapide (Demo)** :
Lance une courte campagne pour vérifier que tout fonctionne.
```bash
./run_demo.sh
```

**Campagne Complète (30 itérations)** :
Lance l'expérience complète utilisée pour le rapport.
```bash
./run_full_campaign.sh
```

### 3. Utilisation Manuelle (CLI)

```bash
# Lancer l'expérience
python3 src/main.py run

# Générer les graphiques d'analyse (nécessite experiment_results.csv)
python3 src/analysis/visualize.py
```


