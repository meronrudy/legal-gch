"""
Train LexGLUE tasks from local datasets.

Expected local dataset directories:
  data/ledgar
  data/ecthr_a
  data/case_hold

Usage examples:
  python train_lexglue.py --tasks ledgar ecthr_a case_hold
  python train_lexglue.py --tasks case_hold --epochs 1 --max-train-samples 2000
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import torch
from datasets import Dataset, DatasetDict, load_from_disk
from transformers import (
    AutoModelForMultipleChoice,
    AutoModelForSequenceClassification,
    AutoTokenizer,
    DataCollatorWithPadding,
    PreTrainedTokenizerBase,
    Trainer,
    TrainingArguments,
    set_seed,
)

from dataset_lock import verify_lock_file

LOGGER = logging.getLogger(__name__)
SUPPORTED_TASKS = ("ledgar", "ecthr_a", "case_hold")
DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "models" / "lexglue"
DEFAULT_DATASET_LOCK = DEFAULT_DATA_DIR / "dataset_lock.json"
DEFAULT_GATE_THRESHOLDS = DEFAULT_DATA_DIR / "model_gate_thresholds.json"


@dataclass
class DataCollatorForMultipleChoice:
    tokenizer: PreTrainedTokenizerBase
    padding: bool = True
    pad_to_multiple_of: int | None = None

    def __call__(self, features: List[Dict[str, List[int]]]) -> Dict[str, torch.Tensor]:
        labels = [feature.pop("labels") for feature in features]
        batch_size = len(features)
        num_choices = len(features[0]["input_ids"])

        flattened_features = []
        for feature in features:
            for choice_idx in range(num_choices):
                flattened_features.append({k: v[choice_idx] for k, v in feature.items()})

        batch = self.tokenizer.pad(
            flattened_features,
            padding=self.padding,
            pad_to_multiple_of=self.pad_to_multiple_of,
            return_tensors="pt",
        )
        batch = {k: v.view(batch_size, num_choices, -1) for k, v in batch.items()}
        batch["labels"] = torch.tensor(labels, dtype=torch.int64)
        return batch


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def _load_task_dataset(data_dir: Path, task: str) -> DatasetDict:
    path = data_dir / task
    if not path.exists():
        raise FileNotFoundError(f"Dataset for task '{task}' not found at: {path}")
    dataset = load_from_disk(str(path))
    if not isinstance(dataset, DatasetDict):
        raise ValueError(f"Dataset at {path} is not a DatasetDict")
    return dataset


def _subset_split(split: Dataset, max_samples: int) -> Dataset:
    if max_samples <= 0 or len(split) <= max_samples:
        return split
    return split.select(range(max_samples))


def _hash_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _hash_tree(path: Path) -> str:
    h = hashlib.sha256()
    for file_path in sorted(p for p in path.rglob("*") if p.is_file()):
        rel = file_path.relative_to(path).as_posix()
        h.update(rel.encode("utf-8"))
        h.update(_hash_file(file_path).encode("utf-8"))
    return h.hexdigest()


def _to_jsonable(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_to_jsonable(v) for v in value]
    if isinstance(value, tuple):
        return [_to_jsonable(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    return value


def _load_gate_thresholds(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _evaluate_gate_results(results: List[Dict[str, Any]], thresholds: Dict[str, Any]) -> Dict[str, Any]:
    task_thresholds = thresholds.get("tasks", {})
    gate_results: Dict[str, Any] = {"tasks": {}, "overall_pass": True}
    for result in results:
        task = result.get("task")
        if not task:
            continue
        metrics = result.get("metrics", {})
        task_policy = task_thresholds.get(task, {})
        metric_name = task_policy.get("metric")
        min_value = task_policy.get("min")
        if not metric_name or min_value is None:
            gate_results["tasks"][task] = {
                "status": "not_evaluated",
                "reason": "threshold_missing",
            }
            continue

        metric_value = metrics.get(metric_name)
        if metric_value is None:
            gate_results["tasks"][task] = {
                "status": "not_evaluated",
                "reason": "metric_missing",
                "metric": metric_name,
            }
            gate_results["overall_pass"] = False
            continue

        passed = float(metric_value) >= float(min_value)
        gate_results["tasks"][task] = {
            "status": "pass" if passed else "fail",
            "metric": metric_name,
            "value": float(metric_value),
            "threshold": float(min_value),
        }
        if not passed:
            gate_results["overall_pass"] = False
    return gate_results


def _accuracy(eval_pred) -> Dict[str, float]:
    logits, labels = eval_pred
    preds = np.argmax(logits, axis=-1)
    return {"accuracy": float((preds == labels).mean())}


def _ecthr_metrics(eval_pred) -> Dict[str, float]:
    logits, labels = eval_pred
    probs = 1.0 / (1.0 + np.exp(-logits))
    preds = (probs >= 0.5).astype(np.int32)
    labels = labels.astype(np.int32)

    tp = np.logical_and(preds == 1, labels == 1).sum()
    fp = np.logical_and(preds == 1, labels == 0).sum()
    fn = np.logical_and(preds == 0, labels == 1).sum()
    micro_f1 = float((2 * tp) / (2 * tp + fp + fn + 1e-8))
    subset_acc = float((preds == labels).all(axis=1).mean())
    return {"micro_f1": micro_f1, "subset_accuracy": subset_acc}


def _build_training_args(
    args: argparse.Namespace,
    output_dir: Path,
    metric_for_best_model: str,
) -> TrainingArguments:
    return TrainingArguments(
        output_dir=str(output_dir),
        overwrite_output_dir=True,
        learning_rate=args.learning_rate,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.gradient_accumulation_steps,
        num_train_epochs=args.epochs,
        weight_decay=args.weight_decay,
        logging_steps=args.logging_steps,
        eval_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=2,
        load_best_model_at_end=True,
        metric_for_best_model=metric_for_best_model,
        greater_is_better=True,
        report_to="none",
        fp16=args.fp16,
        use_cpu=args.use_cpu,
        seed=args.seed,
    )


def _preprocess_ledgar(dataset: DatasetDict, tokenizer, max_length: int) -> DatasetDict:
    def preprocess(batch):
        tokenized = tokenizer(batch["text"], truncation=True, max_length=max_length)
        tokenized["labels"] = batch["label"]
        return tokenized

    return dataset.map(
        preprocess,
        batched=True,
        remove_columns=dataset["train"].column_names,
        desc="Tokenizing LEDGAR",
    )


def _preprocess_ecthr(dataset: DatasetDict, tokenizer, max_length: int) -> tuple[DatasetDict, int]:
    num_labels = len(dataset["train"].features["labels"].feature.names)

    def labels_to_multihot(batch_labels: List[List[int]]) -> List[List[float]]:
        multi_hot = np.zeros((len(batch_labels), num_labels), dtype=np.float32)
        for i, sample_labels in enumerate(batch_labels):
            for label_idx in sample_labels:
                multi_hot[i, label_idx] = 1.0
        return multi_hot.tolist()

    def preprocess(batch):
        texts = [
            "\n\n".join(parts) if isinstance(parts, list) else str(parts)
            for parts in batch["text"]
        ]
        tokenized = tokenizer(texts, truncation=True, max_length=max_length)
        tokenized["labels"] = labels_to_multihot(batch["labels"])
        return tokenized

    processed = dataset.map(
        preprocess,
        batched=True,
        remove_columns=dataset["train"].column_names,
        desc="Tokenizing ECtHR_A",
    )
    return processed, num_labels


def _preprocess_case_hold(dataset: DatasetDict, tokenizer, max_length: int) -> DatasetDict:
    num_choices = len(dataset["train"][0]["endings"])

    def preprocess(batch):
        first_sentences = []
        second_sentences = []
        for context, endings in zip(batch["context"], batch["endings"]):
            first_sentences.extend([context] * len(endings))
            second_sentences.extend(endings)

        tokenized = tokenizer(
            first_sentences,
            second_sentences,
            truncation=True,
            max_length=max_length,
        )

        reshaped = {}
        for key, values in tokenized.items():
            reshaped[key] = [
                values[i : i + num_choices] for i in range(0, len(values), num_choices)
            ]
        reshaped["labels"] = batch["label"]
        return reshaped

    return dataset.map(
        preprocess,
        batched=True,
        remove_columns=dataset["train"].column_names,
        desc="Tokenizing CaseHOLD",
    )


def train_ledgar(args: argparse.Namespace) -> Dict[str, Any]:
    dataset = _load_task_dataset(args.data_dir, "ledgar")
    tokenizer = AutoTokenizer.from_pretrained(args.encoder_model)
    processed = _preprocess_ledgar(dataset, tokenizer, args.max_length)

    train_split = _subset_split(processed["train"], args.max_train_samples)
    eval_split = _subset_split(processed["validation"], args.max_eval_samples)
    num_labels = len(dataset["train"].features["label"].names)

    LOGGER.info("LEDGAR | train=%d eval=%d labels=%d", len(train_split), len(eval_split), num_labels)
    if args.dry_run:
        return {
            "task": "ledgar",
            "dry_run": True,
            "train_samples": len(train_split),
            "eval_samples": len(eval_split),
            "metric_name": "accuracy",
        }

    model = AutoModelForSequenceClassification.from_pretrained(
        args.encoder_model,
        num_labels=num_labels,
    )
    output_dir = args.output_dir / "ledgar"
    trainer = Trainer(
        model=model,
        args=_build_training_args(args, output_dir, metric_for_best_model="eval_accuracy"),
        train_dataset=train_split,
        eval_dataset=eval_split,
        tokenizer=tokenizer,
        data_collator=DataCollatorWithPadding(tokenizer=tokenizer),
        compute_metrics=_accuracy,
    )
    trainer.train()
    metrics = trainer.evaluate()
    LOGGER.info("LEDGAR eval metrics: %s", metrics)
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))
    return {
        "task": "ledgar",
        "train_samples": len(train_split),
        "eval_samples": len(eval_split),
        "metrics": metrics,
        "metric_name": "eval_accuracy",
        "artifact_dir": str(output_dir),
        "artifact_hash": _hash_tree(output_dir),
    }


def train_ecthr_a(args: argparse.Namespace) -> Dict[str, Any]:
    dataset = _load_task_dataset(args.data_dir, "ecthr_a")
    tokenizer = AutoTokenizer.from_pretrained(args.encoder_model)
    processed, num_labels = _preprocess_ecthr(dataset, tokenizer, args.max_length)

    train_split = _subset_split(processed["train"], args.max_train_samples)
    eval_split = _subset_split(processed["validation"], args.max_eval_samples)
    LOGGER.info("ECtHR_A | train=%d eval=%d labels=%d", len(train_split), len(eval_split), num_labels)
    if args.dry_run:
        return {
            "task": "ecthr_a",
            "dry_run": True,
            "train_samples": len(train_split),
            "eval_samples": len(eval_split),
            "metric_name": "micro_f1",
        }

    model = AutoModelForSequenceClassification.from_pretrained(
        args.encoder_model,
        num_labels=num_labels,
        problem_type="multi_label_classification",
    )
    output_dir = args.output_dir / "ecthr_a"
    base_collator = DataCollatorWithPadding(tokenizer=tokenizer)

    def collate_with_float_labels(features):
        batch = base_collator(features)
        if "labels" in batch:
            batch["labels"] = batch["labels"].to(torch.float32)
        return batch

    trainer = Trainer(
        model=model,
        args=_build_training_args(args, output_dir, metric_for_best_model="eval_micro_f1"),
        train_dataset=train_split,
        eval_dataset=eval_split,
        tokenizer=tokenizer,
        data_collator=collate_with_float_labels,
        compute_metrics=_ecthr_metrics,
    )
    trainer.train()
    metrics = trainer.evaluate()
    LOGGER.info("ECtHR_A eval metrics: %s", metrics)
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))
    return {
        "task": "ecthr_a",
        "train_samples": len(train_split),
        "eval_samples": len(eval_split),
        "metrics": metrics,
        "metric_name": "eval_micro_f1",
        "artifact_dir": str(output_dir),
        "artifact_hash": _hash_tree(output_dir),
    }


def train_case_hold(args: argparse.Namespace) -> Dict[str, Any]:
    dataset = _load_task_dataset(args.data_dir, "case_hold")
    tokenizer = AutoTokenizer.from_pretrained(args.mc_model)
    processed = _preprocess_case_hold(dataset, tokenizer, args.max_length)

    train_split = _subset_split(processed["train"], args.max_train_samples)
    eval_split = _subset_split(processed["validation"], args.max_eval_samples)
    LOGGER.info("CaseHOLD | train=%d eval=%d", len(train_split), len(eval_split))
    if args.dry_run:
        return {
            "task": "case_hold",
            "dry_run": True,
            "train_samples": len(train_split),
            "eval_samples": len(eval_split),
            "metric_name": "accuracy",
        }

    model = AutoModelForMultipleChoice.from_pretrained(args.mc_model)
    output_dir = args.output_dir / "case_hold"
    trainer = Trainer(
        model=model,
        args=_build_training_args(args, output_dir, metric_for_best_model="eval_accuracy"),
        train_dataset=train_split,
        eval_dataset=eval_split,
        tokenizer=tokenizer,
        data_collator=DataCollatorForMultipleChoice(tokenizer=tokenizer),
        compute_metrics=_accuracy,
    )
    trainer.train()
    metrics = trainer.evaluate()
    LOGGER.info("CaseHOLD eval metrics: %s", metrics)
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))
    return {
        "task": "case_hold",
        "train_samples": len(train_split),
        "eval_samples": len(eval_split),
        "metrics": metrics,
        "metric_name": "eval_accuracy",
        "artifact_dir": str(output_dir),
        "artifact_hash": _hash_tree(output_dir),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train local LexGLUE datasets")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directory containing task folders (ledgar/ecthr_a/case_hold)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Where to save trained checkpoints",
    )
    parser.add_argument(
        "--tasks",
        nargs="+",
        default=list(SUPPORTED_TASKS),
        choices=SUPPORTED_TASKS,
        help="Task(s) to train",
    )
    parser.add_argument(
        "--encoder-model",
        default="nlpaueb/legal-bert-base-uncased",
        help="Model for LEDGAR + ECtHR_A classification",
    )
    parser.add_argument(
        "--mc-model",
        default="nlpaueb/legal-bert-base-uncased",
        help="Model for CaseHOLD multiple-choice",
    )
    parser.add_argument("--epochs", type=float, default=2.0)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--gradient-accumulation-steps", type=int, default=1)
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    parser.add_argument("--weight-decay", type=float, default=0.01)
    parser.add_argument("--max-length", type=int, default=512)
    parser.add_argument("--logging-steps", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--fp16", action="store_true")
    parser.add_argument(
        "--use-cpu",
        action="store_true",
        help="Force CPU training (avoids MPS/GPU OOM on Apple Silicon).",
    )
    parser.add_argument(
        "--max-train-samples",
        type=int,
        default=0,
        help="Limit train samples per task (0 means full split)",
    )
    parser.add_argument(
        "--max-eval-samples",
        type=int,
        default=0,
        help="Limit eval samples per task (0 means full split)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only validate dataset loading + preprocessing",
    )
    parser.add_argument(
        "--dataset-lock-file",
        type=Path,
        default=DEFAULT_DATASET_LOCK,
        help="Dataset lockfile used for reproducibility checks",
    )
    parser.add_argument(
        "--skip-dataset-lock-check",
        action="store_true",
        help="Skip dataset lock verification preflight",
    )
    parser.add_argument(
        "--gate-thresholds-file",
        type=Path,
        default=DEFAULT_GATE_THRESHOLDS,
        help="Model gate threshold config",
    )
    parser.add_argument(
        "--fail-on-gate",
        action="store_true",
        help="Exit non-zero if model gate thresholds are not met",
    )
    return parser.parse_args()


def main() -> None:
    _setup_logging()
    args = parse_args()
    set_seed(args.seed)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    LOGGER.info("Data dir: %s", args.data_dir)
    LOGGER.info("Output dir: %s", args.output_dir)
    LOGGER.info("Tasks: %s", ", ".join(args.tasks))
    if args.dry_run:
        LOGGER.info("Dry-run enabled: no model training will run.")

    if not args.skip_dataset_lock_check:
        ok, lock_code = verify_lock_file(
            lock_path=args.dataset_lock_file,
            data_dir=args.data_dir,
            fixtures_dir=Path(__file__).resolve().parents[2] / "demos" / "fixtures",
        )
        if not ok:
            raise RuntimeError(lock_code)
        LOGGER.info("Dataset lock verified: %s", args.dataset_lock_file)

    started_at = datetime.datetime.now(datetime.UTC).isoformat()
    results: List[Dict[str, Any]] = []

    if "ledgar" in args.tasks:
        results.append(train_ledgar(args))
    if "ecthr_a" in args.tasks:
        results.append(train_ecthr_a(args))
    if "case_hold" in args.tasks:
        results.append(train_case_hold(args))

    dataset_hashes = {}
    for task in args.tasks:
        dataset_path = args.data_dir / task
        if dataset_path.exists():
            dataset_hashes[task] = "sha256:" + _hash_tree(dataset_path)

    run_manifest = {
        "schema_version": "1",
        "generated_at": datetime.datetime.now(datetime.UTC).isoformat(),
        "started_at": started_at,
        "seed": args.seed,
        "tasks": args.tasks,
        "args": {
            key: (str(value) if isinstance(value, Path) else value)
            for key, value in vars(args).items()
        },
        "dataset_hashes": dataset_hashes,
        "models": {
            "encoder_model": args.encoder_model,
            "mc_model": args.mc_model,
        },
        "results": _to_jsonable(results),
    }

    thresholds = _load_gate_thresholds(args.gate_thresholds_file)
    gate_results = _evaluate_gate_results(results, thresholds)
    run_manifest["gate_thresholds_file"] = str(args.gate_thresholds_file)
    run_manifest["gate_results"] = gate_results

    manifest_path = args.output_dir / "run_manifest.json"
    manifest_path.write_text(json.dumps(run_manifest, indent=2, sort_keys=True), encoding="utf-8")
    LOGGER.info("Run manifest written: %s", manifest_path)

    if args.fail_on_gate and not gate_results.get("overall_pass", False):
        raise RuntimeError("MODEL_GATE_FAILED")

    LOGGER.info("Done.")


if __name__ == "__main__":
    main()
