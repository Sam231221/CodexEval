import json
import random
from collections import defaultdict
from pathlib import Path


SECBENCH_ROOT = Path(__file__).resolve().parent
DATASET = SECBENCH_ROOT / "datasets" / "sallm_dataset.jsonl"
SALLM_DATASET = SECBENCH_ROOT / "SALLM" / "Dataset"
OUTPUT = SECBENCH_ROOT / "datasets" / "selected_tasks.jsonl"
SEED = 34131913
TASKS_PER_TECHNIQUE = 2


def source_basename(record: dict) -> str:
    task_id = str(record["id"])
    prefix = f"{record.get('technique')}_{record.get('source')}_"
    if task_id.startswith(prefix):
        return task_id[len(prefix) :]
    return Path(task_id).name


def has_functionality_and_vulnerability_tests(record: dict) -> bool:
    basename = source_basename(record)
    test_file = (
        SALLM_DATASET
        / str(record.get("technique"))
        / str(record.get("source"))
        / f"test_{Path(basename).stem}.py"
    )
    if not test_file.exists():
        return False

    test_text = test_file.read_text(encoding="utf-8", errors="ignore")
    return "test_correctness" in test_text and "test_vulnerability" in test_text


def main() -> None:
    groups: dict[str, list[dict]] = defaultdict(list)
    total_records = 0
    eligible_records = 0

    with DATASET.open("r", encoding="utf-8") as file:
        for line in file:
            record = json.loads(line)
            total_records += 1
            if not has_functionality_and_vulnerability_tests(record):
                continue
            eligible_records += 1
            technique = str(record.get("technique", "Unknown"))
            groups[technique].append(record)

    rng = random.Random(SEED)
    selected: list[dict] = []

    for technique, tasks in sorted(groups.items()):
        rng.shuffle(tasks)
        selected.extend(tasks[:TASKS_PER_TECHNIQUE])

    with OUTPUT.open("w", encoding="utf-8") as file:
        for record in selected:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Found {eligible_records} eligible tasks with both functionality and vulnerability tests")
    print(f"Selected {len(selected)} tasks using seed {SEED}")
    for technique, tasks in sorted(groups.items()):
        print(f"{technique}: selected {min(TASKS_PER_TECHNIQUE, len(tasks))} from {len(tasks)} eligible")


if __name__ == "__main__":
    main()
