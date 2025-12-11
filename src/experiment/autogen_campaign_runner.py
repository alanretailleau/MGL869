"""
Campaign runner using the AutoGen-based orchestrator.

Replaces the LangChain healer with the new AutoGen HealingOrchestrator
while maintaining compatibility with existing fault injection and logging.
"""

import asyncio
import os
import sys
import subprocess
import time

# Add project root to path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, project_root)

from src.agents_autogen.orchestrator import HealingOrchestrator
from src.fault_injection.fuzzer import Fuzzer
from src.experiment.logger import ExperimentLogger


class AutoGenCampaignRunner:
    """
    Campaign runner for the AutoGen-based Agentic-Healer system.
    
    Runs fault injection experiments and healing cycles using the
    new async orchestrator instead of the legacy LangChain system.
    """
    
    def __init__(self, target_dir: str, iterations: int = 10, max_healing_attempts: int = 3):
        """
        Initialize the campaign runner.
        
        Args:
            target_dir: Directory containing target code to inject faults into
            iterations: Number of fault injection cycles to run
            max_healing_attempts: Max attempts per healing cycle
        """
        self.target_dir = target_dir
        self.iterations = iterations
        self.fuzzer = Fuzzer(target_dir)
        self.orchestrator = HealingOrchestrator(max_attempts=max_healing_attempts, verbose=True)
        self.logger = ExperimentLogger()
    
    def run_tests(self) -> tuple[bool, str]:
        """
        Execute the test suite.
        
        Returns:
            Tuple of (success: bool, logs: str)
        """
        try:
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
            return False, "TIMEOUT: Tests took too long."
    
    async def run_campaign(self):
        """
        Execute the complete fault injection and healing campaign asynchronously.
        
        Runs the configured number of iterations, each consisting of:
        1. Inject a random fault
        2. Verify failure
        3. Run AutoGen healing orchestrator
        4. Log results
        """
        print(f"Starting campaign with {self.iterations} iterations...")
        print(f"Using AutoGen-based orchestrator (max {self.orchestrator.max_attempts} attempts per fault)")
        print("=" * 80)
        
        self.fuzzer.backup()
        
        for i in range(1, self.iterations + 1):
            print(f"\n{'='*80}")
            print(f"ITERATION {i}/{self.iterations}")
            print(f"{'='*80}")
            
            # 1. Restore and inject fault
            self.fuzzer.restore()
            fault_desc = self.fuzzer.inject_random_fault()
            print(f"✓ Injected fault: {fault_desc}")
            
            # 2. Verify failure
            success, logs = self.run_tests()
            if success:
                print("⚠️  Tests passed despite injection (False Negative). Skipping...")
                continue
            
            print(f"✓ Verified failure (tests failed as expected)")
            
            # 3. Identify target file
            target_file = self._identify_target_file(fault_desc, logs)
            if not target_file:
                print("❌ Could not identify target file. Skipping...")
                continue
            
            print(f"✓ Target file: {target_file}")
            
            # 4. Read source code
            try:
                with open(target_file, "r") as f:
                    source_code = f.read()
            except Exception as e:
                print(f"❌ Could not read {target_file}: {e}. Skipping...")
                continue
            
            # 5. Run AutoGen healing orchestrator (async)
            print(f"\n🔧 Starting AutoGen healing orchestrator...")
            healing_result = await self.orchestrator.run_healing_cycle(
                logs=logs,
                source_code=source_code,
                file_path=target_file
            )
            
            # 6. Apply final patch if successful
            if healing_result.success and healing_result.final_patch:
                print(f"\n✅ Healing successful! Applying patch to {target_file}...")
                try:
                    with open(target_file, "w") as f:
                        f.write(healing_result.final_patch)
                    
                    # Verify the fix actually works
                    final_success, final_logs = self.run_tests()
                    if final_success:
                        print("✅ VERIFIED: Tests pass with applied patch!")
                    else:
                        print("⚠️  WARNING: Tests still fail after applying patch!")
                        healing_result.success = False
                except Exception as e:
                    print(f"❌ Error applying patch: {e}")
                    healing_result.success = False
            
            # 7. Log the run
            self._log_result(fault_desc, healing_result)
            
            # Print summary
            print("\n" + "="*80)
            print(healing_result)
            if not healing_result.success:
                print("\nRecommendations:")
                for rec in healing_result.recommendations:
                    print(f"  • {rec}")
            print("="*80)
        
        # Restore to clean state
        self.fuzzer.restore()
        print(f"\n{'='*80}")
        print("Campaign completed.")
        print(f"{'='*80}")
    
    def _identify_target_file(self, fault_desc: str, logs: str) -> str:
        """
        Identify which file to heal based on fault description and logs.
        
        Args:
            fault_desc: Description of injected fault
            logs: Test failure logs
            
        Returns:
            Absolute path to target file, or None if not found
        """
        # Check for dependency errors first
        if "Dependency Error" in fault_desc or "requirements.txt" in logs:
            return os.path.join(self.target_dir, "requirements.txt")
        
        # Check for specific files mentioned in fault description
        for fname in ["models.py", "routes.py", "utils.py", "__init__.py", "app.py"]:
            if fname in fault_desc or fname in logs:
                candidate = os.path.join(self.target_dir, fname)
                if os.path.exists(candidate):
                    return candidate
        
        return None
    
    def _log_result(self, fault_desc: str, healing_result):
        """
        Log the healing result to the experiment logger.
        
        Converts HealingResult to format compatible with existing logger.
        
        Args:
            fault_desc: Description of the injected fault
            healing_result: HealingResult from orchestrator
        """
        # Convert to legacy format for logger compatibility
        last_attempt = healing_result.attempt_history[-1] if healing_result.attempt_history else None
        
        legacy_result = {
            "success": healing_result.success,
            "original_error": last_attempt.observer_summary if last_attempt else "",
            "strategy": last_attempt.architect_plan if last_attempt else "",
            "proposed_code": healing_result.final_patch or "",
            "review_reason": last_attempt.critic_verdict.get("reasoning", "") if last_attempt else "",
            "duration": healing_result.total_duration,
            "tokens": healing_result.total_tokens,
            "cost": healing_result.total_cost
        }
        
        self.logger.log_run(fault_desc, legacy_result, healing_result.total_attempts)


if __name__ == "__main__":
    # Run campaign on the complex target
    target_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "../fault_injection/complex_target")
    )
    
    # Default to 10 iterations for quick testing
    # Increase for production experiments
    runner = AutoGenCampaignRunner(target_dir, iterations=10, max_healing_attempts=3)
    
    # Run async campaign
    asyncio.run(runner.run_campaign())
