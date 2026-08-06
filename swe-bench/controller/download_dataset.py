from pathlib import Path
import json

from datasets import load_dataset


OUTPUT = Path("datasets/swebench_verified.jsonl")


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    dataset = load_dataset(
        "SWE-bench/SWE-bench_Verified",
        split="test",
    )

    with OUTPUT.open("w", encoding="utf-8") as file:
        for row in dataset:
            file.write(json.dumps(dict(row), ensure_ascii=False) + "\n")

    print(f"Saved {len(dataset)} instances to {OUTPUT}")


if __name__ == "__main__":
    main()