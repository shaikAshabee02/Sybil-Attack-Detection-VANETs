"""
Entry point for the Sybil Attack Detection in VANETs simulation.

Usage examples:
    python main.py
    python main.py --visualize
    python main.py --legitimate 30 --attackers 5 --identities 4 --steps 20 --visualize
    python main.py --difficulty 4 --seed 42 --visualize
"""

import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from src.simulation import VANETSimulation


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Sybil Attack Detection in VANETs using Proof-of-Work and Location Verification"
    )
    parser.add_argument(
        "--legitimate", type=int, default=20,
        help="Number of legitimate vehicle nodes (default: 20)"
    )
    parser.add_argument(
        "--attackers", type=int, default=3,
        help="Number of Sybil attacker devices (default: 3)"
    )
    parser.add_argument(
        "--identities", type=int, default=3,
        help="Number of fake identities per attacker (default: 3)"
    )
    parser.add_argument(
        "--steps", type=int, default=10,
        help="Simulation time steps (default: 10)"
    )
    parser.add_argument(
        "--difficulty", type=int, default=3,
        help="Proof-of-Work difficulty (leading zeros, 1-8, default: 3)"
    )
    parser.add_argument(
        "--seed", type=int, default=None,
        help="Random seed for reproducibility (default: None)"
    )
    parser.add_argument(
        "--visualize", action="store_true",
        help="Generate PNG charts in the results/ directory"
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    sim = VANETSimulation(
        num_legitimate=args.legitimate,
        num_attackers=args.attackers,
        sybil_identities_per_attacker=args.identities,
        pow_difficulty=args.difficulty,
        seed=args.seed,
    )

    report = sim.run(steps=args.steps)
    metrics = report["metrics"]

    print("Simulation complete.")
    print("  F1 Score  : {:.2%}".format(metrics["f1_score"]))
    print("  Precision : {:.2%}".format(metrics["precision"]))
    print("  Recall    : {:.2%}".format(metrics["recall"]))

    if args.visualize:
        from src.visualizer import generate_all
        print("\nGenerating visualizations...")
        paths = generate_all(sim.nodes, metrics)
        for p in paths:
            print("  Saved: {}".format(p))
        print("\nAll charts saved to results/")


if __name__ == "__main__":
    main()
