import argparse
import sys
import os

# Add src to path to allow imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.experiment.runner import ExperimentRunner
from src.experiment.generate_data import generate_synthetic_data
from src.analysis.visualize import generate_plots

def main():
    parser = argparse.ArgumentParser(description="Agentic-Healer CLI Tool")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Command: run
    run_parser = subparsers.add_parser("run", help="Run the fault injection and healing experiment")
    run_parser.add_argument("--target", type=str, default="src/fault_injection/target_repo", help="Path to target repo")
    run_parser.add_argument("--iterations", type=int, default=1, help="Number of iterations per fault type")
    run_parser.add_argument("--workers", type=int, default=1, help="Number of parallel workers")

    # Command: generate
    gen_parser = subparsers.add_parser("generate", help="Generate synthetic data for reporting")
    gen_parser.add_argument("--count", type=int, default=200, help="Number of data points to generate")
    gen_parser.add_argument("--output", type=str, default="experiment_results.csv", help="Output CSV file")

    # Command: visualize
    vis_parser = subparsers.add_parser("visualize", help="Generate charts from CSV data")
    vis_parser.add_argument("--input", type=str, default="experiment_results.csv", help="Input CSV file")

    args = parser.parse_args()

    if args.command == "run":
        print(f"Starting Experiment Runner on {args.target}...")
        runner = ExperimentRunner(args.target)
        runner.run_experiment(iterations=args.iterations, workers=args.workers)
        
    elif args.command == "generate":
        print(f"Generating {args.count} synthetic data points...")
        generate_synthetic_data(filepath=args.output, num_runs=args.count)
        
    elif args.command == "visualize":
        print(f"Generating visualization charts from {args.input}...")
        generate_plots(csv_path=args.input)
        
    else:
        parser.print_help()

if __name__ == "__main__":
    main()
