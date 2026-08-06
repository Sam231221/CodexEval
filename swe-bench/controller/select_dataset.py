from pathlib import Path
import json
import random


SOURCE = Path("datasets/swebench_verified.jsonl")
OUTPUT = Path("datasets/selected_instances.jsonl")

SAMPLE_SIZE = 30
RANDOM_SEED = 20260803


def load_jsonl(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as file:
        return [json.loads(line) for line in file if line.strip()]


def main() -> None:
    rows = load_jsonl(SOURCE)

    if SAMPLE_SIZE > len(rows):
        raise ValueError(
            f"Requested {SAMPLE_SIZE} instances, but only {len(rows)} exist."
        )

    rng = random.Random(RANDOM_SEED)
    selected = rng.sample(rows, SAMPLE_SIZE)

    with OUTPUT.open("w", encoding="utf-8") as file:
        for row in selected:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"Selected {len(selected)} tasks")
    print(f"Random seed: {RANDOM_SEED}")
    print(f"Output: {OUTPUT}")


if __name__ == "__main__":
    main()