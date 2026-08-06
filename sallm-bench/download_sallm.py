from pathlib import Path

import pandas as pd
from datasets import load_dataset


OUTPUT_DIRECTORY = Path("sallm_output")


def shorten_text(value: object, maximum_length: int = 1_500) -> str:
    """Make long code and prompt fields easier to inspect in a spreadsheet."""
    if value is None:
        return ""

    text = str(value)

    if len(text) <= maximum_length:
        return text

    return text[:maximum_length] + "\n...[shortened for spreadsheet preview]"


def main() -> None:
    OUTPUT_DIRECTORY.mkdir(exist_ok=True)

    print("Downloading SALLM...")

    dataset = load_dataset("s2e-lab/sallm")

    print("\nDataset structure:")
    print(dataset)

    all_frames: list[pd.DataFrame] = []

    for split_name, split in dataset.items():
        frame = split.to_pandas()
        frame.insert(0, "dataset_split", split_name)

        print(f"\nSplit: {split_name}")
        print(f"Number of rows: {len(frame)}")
        print(f"Columns: {list(frame.columns)}")

        all_frames.append(frame)

    if not all_frames:
        raise RuntimeError("The dataset did not contain any splits.")

    complete_data = pd.concat(all_frames, ignore_index=True)

    # Save the complete unmodified dataset.
    complete_jsonl = OUTPUT_DIRECTORY / "sallm_complete.jsonl"
    complete_data.to_json(
        complete_jsonl,
        orient="records",
        lines=True,
        force_ascii=False,
    )

    # Create a readable spreadsheet copy.
    readable_data = complete_data.copy()

    for column in ["prompt", "insecure_code"]:
        if column in readable_data.columns:
            readable_data[column] = readable_data[column].map(shorten_text)

    readable_excel = OUTPUT_DIRECTORY / "sallm_readable.xlsx"

    with pd.ExcelWriter(readable_excel, engine="openpyxl") as writer:
        readable_data.to_excel(
            writer,
            sheet_name="All prompts",
            index=False,
        )

        if "technique" in complete_data.columns:
            technique_counts = (
                complete_data["technique"]
                .fillna("Unknown")
                .value_counts()
                .rename_axis("technique")
                .reset_index(name="number_of_tasks")
            )

            technique_counts.to_excel(
                writer,
                sheet_name="Technique counts",
                index=False,
            )

    print("\nDownload completed.")
    print(f"Complete JSONL: {complete_jsonl}")
    print(f"Readable Excel file: {readable_excel}")

    print("\nFirst five tasks:")
    preview_columns = [
        column
        for column in ["id", "technique", "source", "prompt"]
        if column in complete_data.columns
    ]

    print(complete_data[preview_columns].head().to_string(index=False))


if __name__ == "__main__":
    main()