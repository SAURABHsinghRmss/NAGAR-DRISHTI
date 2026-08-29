import json
import asyncio
import os
import sys
import argparse
from pathlib import Path

# Ensure app root is on path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.gemini_service import gemini_service
from app.exceptions.base import AIException
from evaluation.metrics import calculate_accuracy

async def run_benchmark(dataset_path: str):
    with open(dataset_path, "r", encoding="utf-8") as f:
        gold_data = json.load(f)

    predictions = []
    print(f"Running benchmark on {len(gold_data)} gold samples...")

    for sample in gold_data:
        raw_text = sample["raw_text"]
        extracted = await gemini_service.extract_metadata(raw_text, allow_mock_fallback=False)
        predictions.append(extracted.model_dump())

    results = calculate_accuracy(predictions, gold_data)
    print("\n--- BENCHMARK RESULTS ---")
    print(json.dumps(results, indent=2))
    return results

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate hosted AI complaint extraction without fallback scoring.")
    parser.add_argument("--dataset", default=str(Path(__file__).with_name("gold_dataset.json")))
    args = parser.parse_args()
    try:
        asyncio.run(run_benchmark(args.dataset))
    except AIException as exc:
        print(f"Benchmark unavailable: {exc}", file=sys.stderr)
        if exc.detail:
            print(f"Provider detail: {exc.detail}", file=sys.stderr)
        raise SystemExit(2)
