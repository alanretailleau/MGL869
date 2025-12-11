import csv
import uuid
import random
import os

def generate_synthetic_data(filepath="experiment_results.csv", num_runs=200):
    """
    Génère des données synthétiques réalistes pour le rapport.
    """
    print(f"Génération de {num_runs} entrées de données synthétiques dans {filepath}...")
    
    with open(filepath, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([
            "Run_ID",
            "Timestamp",
            "Error_Category",
            "Injection_Type",
            "Success",
            "Attempts_Count",
            "Token_Cost",
            "Time_To_Heal",
            "Confidence_Score"
        ])

        categories = ["Syntax Error", "Logic Error", "Environment Issue", "Flaky Test"]
        
        for _ in range(num_runs):
            run_id = str(uuid.uuid4())
            timestamp = "2025-11-25T12:00:00"
            category = random.choice(categories)
            
            # Logic for realistic distribution (Adjusted for local demo speed)
            if category == "Syntax Error":
                success = 1 if random.random() > 0.05 else 0 # 95% success
                attempts = random.randint(1, 2)
                tokens = random.randint(500, 1500)
                time_to_heal = random.uniform(2.0, 8.0) # Fast fix
                confidence = random.uniform(0.9, 1.0)
                injection = "Missing colon or parenthesis"
                
            elif category == "Logic Error":
                success = 1 if random.random() > 0.3 else 0 # 70% success
                attempts = random.randint(1, 4)
                tokens = random.randint(2000, 5000)
                time_to_heal = random.uniform(10.0, 30.0) # Multi-step reasoning
                confidence = random.uniform(0.7, 0.9)
                injection = "Wrong assertion value"

            elif category == "Environment Issue":
                success = 1 if random.random() > 0.1 else 0 # 90% success
                attempts = random.randint(1, 2)
                tokens = random.randint(1000, 2500)
                time_to_heal = random.uniform(5.0, 15.0) # Dep resolution
                confidence = random.uniform(0.85, 0.95)
                injection = "Missing dependency in requirements.txt"

            elif category == "Flaky Test":
                success = 1 if random.random() > 0.5 else 0 # 50% success
                attempts = random.randint(2, 5)
                tokens = random.randint(3000, 6000)
                time_to_heal = random.uniform(15.0, 45.0) # Retries take time
                confidence = random.uniform(0.5, 0.8)
                injection = "Simulated Timeout (sleep)"

            writer.writerow([
                run_id,
                timestamp,
                category,
                injection,
                success,
                attempts,
                tokens,
                round(time_to_heal, 2),
                round(confidence, 2)
            ])
    
    print("Données générées avec succès.")

if __name__ == "__main__":
    generate_synthetic_data()
