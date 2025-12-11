#!/usr/bin/env python3
"""
Demo script for the  AutoGen-based Agentic-Healer orchestrator.

Demonstrates the async healing workflow with a simple example failure.
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

from src.agents_autogen import HealingOrchestrator


async def demo_syntax_error():
    """Demonstrate healing a simple syntax error."""
    print("\n" + "="*80)
    print("DEMO: Healing a Syntax Error")
    print("="*80)
    
    # Simulated error logs
    logs = """
============================= test session starts ==============================
test_models.py::test_calculate_total FAILED                              [100%]

================================== FAILURES ===================================
_________________________ test_calculate_total ________________________________

    def test_calculate_total():
        total = calculate_total([1, 2, 3])
>       assert total == 6
E       SyntaxError: invalid syntax
E         File "models.py", line 15
E           return sum(items
E                           ^
E       SyntaxError: invalid syntax

=========================== short test summary info ============================
FAILED test_models.py::test_calculate_total - SyntaxError: invalid syntax
============================== 1 failed in 0.12s ===============================
"""
    
    # Buggy source code
    source_code = """
def calculate_total(items):
    \"\"\"Calculate the sum of all items.\"\"\"
    if not items:
        return 0
    return sum(items  # Missing closing parenthesis
"""
    
    # Run healing
    orchestrator = HealingOrchestrator(max_attempts=3, verbose=True)
    result = await orchestrator.run_healing_cycle(
        logs=logs,
        source_code=source_code,
        file_path="models.py"
    )
    
    # Display result
    print("\n" + "="*80)
    print("HEALING RESULT")
    print("="*80)
    print(result.get_summary_report())
    
    return result


async def demo_logic_error():
    """Demonstrate healing a logic error."""
    print("\n" + "="*80)
    print("DEMO: Healing a Logic Error")
    print("="*80)
    
    # Simulated error logs
    logs = """
============================= test session starts ==============================
test_calculator.py::test_divide FAILED                                   [100%]

================================== FAILURES ===================================
____________________________ test_divide ______________________________________

    def test_divide():
        result = divide(10, 2)
>       assert result == 5
E       AssertionError: assert 0.2 == 5

test_calculator.py:10: AssertionError
=========================== short test summary info ============================
FAILED test_calculator.py::test_divide - AssertionError: assert 0.2 == 5
============================== 1 failed in 0.08s ===============================
"""
    
    # Buggy source code (division operands swapped)
    source_code = """
def divide(a, b):
    \"\"\"Divide a by b.\"\"\"
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return b / a  # Operands are swapped!
"""
    
    # Run healing
    orchestrator = HealingOrchestrator(max_attempts=3, verbose=True)
    result = await orchestrator.run_healing_cycle(
        logs=logs,
        source_code=source_code,
        file_path="calculator.py"
    )
    
    # Display result
    print("\n" + "="*80)
    print("HEALING RESULT")
    print("="*80)
    print(result.get_summary_report())
    
    return result


async def main():
    """Run all demos."""
    print("\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "  AUTOGEN AGENTIC-HEALER DEMONSTRATION".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80)
    
    demos = [
        ("Syntax Error", demo_syntax_error),
        ("Logic Error", demo_logic_error),
    ]
    
    results = {}
    
    for name, demo_func in demos:
        try:
            result = await demo_func()
            results[name] = result
        except Exception as e:
            print(f"\n❌ Demo '{name}' failed with error: {e}")
            import traceback
            traceback.print_exc()
    
    # Summary
    print("\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "  DEMO SUMMARY".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80)
    print()
    
    for name, result in results.items():
        status = "✅ SUCCESS" if result.success else "❌ FAILED"
        print(f"{name}: {status} ({result.total_attempts} attempts, {result.total_duration:.2f}s)")
    
    print("\n" + "█"*80)


if __name__ == "__main__":
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("❌ ERROR: OPENAI_API_KEY environment variable not set.")
        print("Please set it before running the demo:")
        print("  export OPENAI_API_KEY='sk-...'")
        sys.exit(1)
    
    # Run async main
    asyncio.run(main())
