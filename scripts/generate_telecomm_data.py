import argparse
from telecom_fsm.source import seed

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a transactional, named source batch")
    parser.add_argument("--incremental", action="store_true")
    parser.add_argument("--batch")
    parser.add_argument("--count", type=int)
    parser.add_argument("--updates", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--anomaly-rate", type=float, default=0.025)
    args = parser.parse_args()
    print(
        seed(
            args.batch or ("delta-1" if args.incremental else "initial"),
            args.incremental,
            args.count if args.count is not None else (500 if args.incremental else 15000),
            args.updates,
            args.seed,
            args.anomaly_rate,
        )
    )
