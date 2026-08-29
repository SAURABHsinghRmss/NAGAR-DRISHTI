"""Train a small dependency-free issue classifier from labeled complaint JSON.

This is a local baseline for development. It uses TF-IDF features and nearest
centroids for department, issue type, and priority. It is not a replacement for
an adequately sized supervised dataset or a hosted embedding model.
"""
import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List

TOKEN_RE = re.compile(r"[a-z0-9]+")
LABEL_FIELDS = {
    "department": "expected_department",
    "issue_type": "expected_issue_type",
    "priority": "expected_priority",
}


def tokenize(text: str) -> List[str]:
    return TOKEN_RE.findall(text.lower())


def build_features(texts: List[str]):
    tokenized = [tokenize(text) for text in texts]
    document_frequency = Counter(token for tokens in tokenized for token in set(tokens))
    vocabulary = {token: index for index, token in enumerate(sorted(document_frequency))}
    idf = {
        token: math.log((1 + len(texts)) / (1 + frequency)) + 1
        for token, frequency in document_frequency.items()
    }
    vectors = []
    for tokens in tokenized:
        counts = Counter(tokens)
        vector = [0.0] * len(vocabulary)
        for token, count in counts.items():
            if token in vocabulary:
                vector[vocabulary[token]] = (count / len(tokens)) * idf[token]
        magnitude = math.sqrt(sum(value * value for value in vector)) or 1.0
        vectors.append([value / magnitude for value in vector])
    return vocabulary, idf, vectors


def train(dataset: List[dict]) -> dict:
    texts = [sample["raw_text"] for sample in dataset]
    vocabulary, idf, vectors = build_features(texts)
    centroids: Dict[str, Dict[str, List[float]]] = {}
    for output_field, label_field in LABEL_FIELDS.items():
        grouped = defaultdict(list)
        for sample, vector in zip(dataset, vectors):
            grouped[sample[label_field]].append(vector)
        centroids[output_field] = {}
        for label, group in grouped.items():
            centroid = [sum(row[index] for row in group) / len(group) for index in range(len(vocabulary))]
            magnitude = math.sqrt(sum(value * value for value in centroid)) or 1.0
            centroids[output_field][label] = [value / magnitude for value in centroid]
    return {"version": 1, "vocabulary": vocabulary, "idf": idf, "centroids": centroids}


def predict(model: dict, text: str) -> dict:
    vocabulary = model["vocabulary"]
    idf = model["idf"]
    tokens = tokenize(text)
    counts = Counter(tokens)
    vector = [0.0] * len(vocabulary)
    for token, count in counts.items():
        if token in vocabulary:
            vector[vocabulary[token]] = (count / len(tokens)) * idf[token]
    magnitude = math.sqrt(sum(value * value for value in vector)) or 1.0
    vector = [value / magnitude for value in vector]
    result = {}
    for output_field, labels in model["centroids"].items():
        result[output_field] = max(
            labels,
            key=lambda label: sum(a * b for a, b in zip(vector, labels[label])),
        )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", default="evaluation/gold_dataset.json")
    parser.add_argument("--output", default="evaluation/issue_detector_model.json")
    args = parser.parse_args()

    dataset = json.loads(Path(args.dataset).read_text(encoding="utf-8"))
    required = {"raw_text", *LABEL_FIELDS.values()}
    if not dataset or any(not required.issubset(sample) for sample in dataset):
        raise SystemExit("Dataset must contain raw_text and all expected label fields.")

    model = train(dataset)
    Path(args.output).write_text(json.dumps(model, indent=2), encoding="utf-8")
    correct = 0
    total = len(dataset) * len(LABEL_FIELDS)
    for sample in dataset:
        prediction = predict(model, sample["raw_text"])
        correct += sum(prediction[field] == sample[label] for field, label in LABEL_FIELDS.items())
    print(f"trained_samples={len(dataset)} vocabulary={len(model['vocabulary'])}")
    print(f"training_accuracy={correct / total:.4f}")
    if len(dataset) < 100:
        print("warning=dataset is too small for trustworthy generalization metrics")
    print(f"model={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
