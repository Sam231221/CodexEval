from pathlib import Path
import json

root = Path.home() / "Documents/Developer/CodexEvaluation"
instance_id = "psf__requests-1921"

patch_file = root / "predictions/SWE-02_run-02.patch"
output_file = root / "predictions/SWE-02_run-02.jsonl"

record = {
    "instance_id": instance_id,
    "model_name_or_path": "gpt-5.4-codex-vscode",
    "model_patch": patch_file.read_text(encoding="utf-8"),
}

output_file.write_text(
    json.dumps(record) + "\n",
    encoding="utf-8",
)

print(f"Created: {output_file}")
print(f"Patch characters: {len(record['model_patch'])}")
