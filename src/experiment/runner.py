import os
import sys
import subprocess
import time
import shutil
import concurrent.futures
from ..agents.healer_system import HealerSystem
from ..fault_injection.injector import FaultInjector
from .logger import ExperimentLogger

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

class ExperimentRunner:
    def __init__(self, repo_path):
        self.repo_path = repo_path
        self.logger = ExperimentLogger()

    def _run_single_experiment(self, worker_id, fault_name, inject_func, target_repo_copy):
        """Exécute une seule expérience isolée."""
        try:
            print(f"[Worker {worker_id}] Démarrage test: {fault_name}")
            
            injector = FaultInjector(target_repo_copy)
            healer = HealerSystem()
            
            # 1. Reset
            injector.reset()
            
            # 2. Inject
            # inject_func is bound to a DIFFERENT injector instance (created in _run_single_experiment_by_name)
            # But that instance was created with `target_repo_copy`.
            # So `inject_func` should work on `target_repo_copy`.
            
            # However, inside `_run_single_experiment`, I create ANOTHER `injector = FaultInjector(target_repo_copy)`.
            # And I call `injector.reset()`.
            # Then I call `worker_inject_func()`.
            
            # Wait, let's look at the code I wrote in `_run_single_experiment`:
            
            # ...
            # injector = FaultInjector(target_repo_copy)
            # ...
            # injector.reset()
            # ...
            method_name = inject_func.__name__
            worker_inject_func = getattr(injector, method_name)
            
            worker_inject_func()
            
            # 3. Verify Failure
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "pytest", injector.test_path],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                success = result.returncode == 0
                logs = result.stdout + result.stderr
            except subprocess.TimeoutExpired:
                success = False
                logs = "TIMEOUT: Les tests ont pris trop de temps."

            if success:
                print(f"[Worker {worker_id}] SKIP: Test passé malgré injection ({fault_name})")
                return

            # 4. Heal
            if "Logic" in fault_name or "Timeout" in fault_name:
                target_file = injector.test_path
            else:
                target_file = injector.app_path
                
            with open(target_file, "r") as f:
                source_code = f.read()
                
            heal_result = healer.heal(logs, source_code)
            
            # 5. Apply Fix
            if heal_result["proposed_code"]:
                with open(target_file, "w") as f:
                    f.write(heal_result["proposed_code"])
            
            # 6. Verify Fix
            try:
                result = subprocess.run(
                    [sys.executable, "-m", "pytest", injector.test_path],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                final_success = result.returncode == 0
            except subprocess.TimeoutExpired:
                final_success = False
                
            heal_result["success"] = final_success
            
            if final_success:
                print(f"[Worker {worker_id}] ✅ SUCCÈS ({fault_name})")
            else:
                print(f"[Worker {worker_id}] ❌ ÉCHEC ({fault_name})")

            # 7. Log (Thread safe enough for CSV append usually, or use lock if needed)
            self.logger.log_run(fault_name, heal_result)
        except Exception as e:
            print(f"[Worker {worker_id}] CRITICAL ERROR: {e}")
            import traceback
            traceback.print_exc()

    def run_experiment(self, iterations=1, workers=1):
        """Lance la suite d'expériences en parallèle."""
        print(f"Démarrage de la suite d'expériences ({iterations} itérations, {workers} workers)...")
        
        # Define faults (name, method_name)
        faults_def = [
            ("Syntax Error", "inject_syntax_error"),
            ("Logic Error (Assertion)", "inject_logic_error"),
            ("Logic Error (Implementation)", "inject_hard_logic_error"),
            ("Typo Error", "inject_typo_error"),
            ("Dependency Error", "inject_dependency_error"),
            ("Regex Error", "inject_regex_error"),
            ("Off-by-one Error", "inject_off_by_one_error")
        ]

        # Create worker directories
        worker_dirs = []
        for w in range(workers):
            w_dir = f"{self.repo_path}_worker_{w}"
            if os.path.exists(w_dir):
                shutil.rmtree(w_dir)
            shutil.copytree(self.repo_path, w_dir)
            worker_dirs.append(w_dir)

        tasks = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            for i in range(iterations):
                for fault_name, method_name in faults_def:
                    # Assign a worker dir (round robin or random, here simple modulo)
                    # Actually, we need to submit tasks and let them pick a free worker dir?
                    # Simpler: Just submit all tasks, and inside task pick a worker dir based on thread ID?
                    # Or better: Create a queue of worker dirs.
                    pass
            
            # Better approach for simple parallel:
            # Submit N tasks. Each task needs exclusive access to a directory.
            # Since we have `workers` directories and `workers` threads, we can map 1:1 if we pass worker_id.
            
            # We want to run (iterations * len(faults)) total tasks.
            # We can just submit them all.
            
            # But wait, `ThreadPoolExecutor` doesn't guarantee which thread gets which task easily without thread locals.
            # Let's just use a queue of available worker directories.
            import queue
            dir_queue = queue.Queue()
            for d in worker_dirs:
                dir_queue.put(d)

            def task_wrapper(f_name, m_name):
                w_dir = dir_queue.get() # Block until one available
                try:
                    worker_id = w_dir.split("_")[-1]
                    # We need a dummy injector just to get the method? No, we use method name string.
                    # But we need to pass the method itself? No, pass name.
                    
                    # We need to pass the unbound function? No, the _run_single_experiment instantiates Injector.
                    # So we just need to pass the method name.
                    
                    # But wait, `_run_single_experiment` takes `inject_func`.
                    # Let's change `_run_single_experiment` to take `method_name`.
                    
                    self._run_single_experiment_by_name(worker_id, f_name, m_name, w_dir)
                finally:
                    dir_queue.put(w_dir)

            for i in range(iterations):
                for fault_name, method_name in faults_def:
                    executor.submit(task_wrapper, fault_name, method_name)

        # Cleanup
        for w_dir in worker_dirs:
            shutil.rmtree(w_dir)
        print("\nExpériences terminées.")

    def _run_single_experiment_by_name(self, worker_id, fault_name, method_name, target_repo_copy):
        """Helper to run experiment by method name."""
        injector = FaultInjector(target_repo_copy)
        # Get the bound method
        inject_func = getattr(injector, method_name)
        self._run_single_experiment(worker_id, fault_name, inject_func, target_repo_copy)

    # Keep old method for compatibility if needed, or remove.
    # I replaced the whole class logic, so I need to include the old methods if I want to keep them, 
    # but I am rewriting the class.
    
    # Removed duplicate method definition

if __name__ == "__main__":
    repo_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "../fault_injection/target_repo"))
    runner = ExperimentRunner(repo_path)
    runner.run_experiment()
