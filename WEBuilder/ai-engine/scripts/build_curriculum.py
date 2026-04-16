from __future__ import annotations

import argparse
from pathlib import Path

from app.training.curriculum import CurriculumConfig, load_curriculum_config, write_curriculum
from app.schemas import GenerationMode


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a synthetic website-building curriculum for WEBuilder modes.")
    parser.add_argument("--config", type=Path, default=None, help="Optional JSON config file.")
    parser.add_argument("--mode", choices=[mode.value for mode in GenerationMode], default=None)
    parser.add_argument("--train-samples", type=int, default=96)
    parser.add_argument("--val-samples", type=int, default=16)
    parser.add_argument("--max-sections", type=int, default=7)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    if args.config:
        config = load_curriculum_config(args.config)
    else:
        if args.mode is None:
            raise SystemExit("--mode is required when --config is not provided.")
        config = CurriculumConfig(
            mode=GenerationMode(args.mode),
            train_samples=args.train_samples,
            val_samples=args.val_samples,
            max_sections=args.max_sections,
            seed=args.seed,
        )

    train_path, val_path = write_curriculum(config, args.output_dir)
    print(f"train={train_path}")
    print(f"val={val_path}")


if __name__ == "__main__":
    main()

