import os
import sys
import subprocess
import time
from ..agents.healer_system import HealerSystem
from ..fault_injection.fuzzer import Fuzzer
from .logger import ExperimentLogger

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

class CampaignRunner:
    def __init__(self, target_dir, iterations=10):
        self.target_dir = target_dir
        self.iterations = iterations
        self.fuzzer = Fuzzer(target_dir)
        self.healer = HealerSystem()
        self.logger = ExperimentLogger()

    def run_tests(self):
        """Exécute les tests pytest."""
        try:
            # Run tests from project root, adding src to PYTHONPATH
            env = os.environ.copy()
            env["PYTHONPATH"] = os.getcwd()
            
            result = subprocess.run(
                [sys.executable, "-m", "pytest", self.target_dir],
                capture_output=True,
                text=True,
                timeout=15,
                env=env
            )
            return result.returncode == 0, result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            return False, "TIMEOUT: Les tests ont pris trop de temps."

    def run_campaign(self):
        print(f"Démarrage de la campagne de {self.iterations} itérations...")
        self.fuzzer.backup()
        
        for i in range(1, self.iterations + 1):
            print(f"\n--- Itération {i}/{self.iterations} ---")
            
            # 1. Restore & Inject
            self.fuzzer.restore()
            fault_desc = self.fuzzer.inject_random_fault()
            print(f"Faute injectée : {fault_desc}")
            
            # 2. Verify Failure
            success, logs = self.run_tests()
            if success:
                print("Test passé malgré l'injection (Faux Négatif). Skip.")
                continue
                
            total_duration = 0
            total_tokens = 0
            last_heal_result = {}
            attempts = 0
            max_attempts = 3 # Allow up to 3 healing attempts
            final_success = False
            
            # Identify target file
            target_file = None
            # Check requirements.txt first if dependency error
            if "Dependency Error" in fault_desc or "requirements.txt" in logs:
                target_file = os.path.join(self.target_dir, "requirements.txt")
            else:
                for fname in ["models.py", "routes.py", "utils.py"]:
                    if fname in fault_desc:
                        target_file = os.path.join(self.target_dir, fname)
                        break
            
            if not target_file:
                print("Impossible d'identifier le fichier cible. Skip.")
                continue

            while attempts < max_attempts and not final_success:
                attempts += 1
                print(f"--- Tentative de réparation {attempts}/{max_attempts} ---")
                
                with open(target_file, "r") as f:
                    source_code = f.read()
                    
                heal_result = self.healer.heal(logs, source_code)
                total_duration += heal_result.get("duration", 0)
                total_tokens += heal_result.get("tokens", 0)
                last_heal_result = heal_result
                
                # Apply fix
                if heal_result["proposed_code"]:
                    with open(target_file, "w") as f:
                        f.write(heal_result["proposed_code"])
                
                # Verify Fix
                final_success, new_logs = self.run_tests()
                heal_result["success"] = final_success
                
                if final_success:
                    print("✅ SUCCÈS : Réparation validée.")
                else:
                    print(f"❌ ÉCHEC : Réparation invalide (Tentative {attempts}).")
                    logs = new_logs # Update logs for next iteration
            
            # 6. Log
            # Update duration and tokens in result to reflect total time/cost
            last_heal_result["duration"] = total_duration
            last_heal_result["tokens"] = total_tokens
            
            # Extract category from strategy string again if needed, or use fault_desc
            # We pass fault_desc to logger so it knows the ground truth injection type
            
            self.logger.log_run(fault_desc, last_heal_result, attempts)
            
        self.fuzzer.restore()
        print("\nCampagne terminée.")

if __name__ == "__main__":
    target_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../fault_injection/complex_target"))
    # Default to 30 iterations for balanced data
    runner = CampaignRunner(target_dir, iterations=30)
    runner.run_campaign()
