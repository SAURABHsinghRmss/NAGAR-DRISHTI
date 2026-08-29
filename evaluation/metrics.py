from typing import List, Dict, Any

def calculate_accuracy(predictions: List[Dict[str, Any]], gold_standards: List[Dict[str, Any]]) -> Dict[str, float]:
    """
    Computes accuracy metrics comparing predicted extractions against gold standards.
    """
    if len(predictions) != len(gold_standards):
        raise ValueError("Predictions and gold standards must contain the same number of samples.")

    total = len(gold_standards)
    if total == 0:
        return {
            "total_samples": 0,
            "department_accuracy": 0.0,
            "issue_type_accuracy": 0.0,
            "priority_accuracy": 0.0,
        }

    dept_matches = 0
    issue_matches = 0
    priority_matches = 0

    for pred, gold in zip(predictions, gold_standards):
        if pred.get("department", "").strip().lower() == gold.get("expected_department", "").strip().lower():
            dept_matches += 1
        if pred.get("issue_type", "").strip().lower() == gold.get("expected_issue_type", "").strip().lower():
            issue_matches += 1
        if pred.get("priority", "").strip().lower() == gold.get("expected_priority", "").strip().lower():
            priority_matches += 1

    return {
        "total_samples": total,
        "department_accuracy": round(dept_matches / total, 4),
        "issue_type_accuracy": round(issue_matches / total, 4),
        "priority_accuracy": round(priority_matches / total, 4),
    }
