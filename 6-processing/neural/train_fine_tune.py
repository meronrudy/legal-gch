"""
Training CLI for neural components.

This script trains three components end to end:
1. Legal-BERT token classifier for entity extraction (NER)
2. T5-based IR synthesizer (text -> JSON IR)
3. T5-based text realizer (IR JSON -> text)
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path
from typing import Callable

from datasets import Dataset, load_from_disk
from transformers import (
    DataCollatorForSeq2Seq,
    DataCollatorForTokenClassification,
    Seq2SeqTrainer,
    Seq2SeqTrainingArguments,
    Trainer,
    TrainingArguments,
    set_seed,
)

from generate_datasets import (
    generate_ir_synth_dataset,
    generate_ner_dataset,
    generate_realizer_dataset,
)
from legal_bert_extraction import LegalBERTExtractor
from neural_ir_synthesizer import NeuralIRSynthesizer
from neural_realizer import NeuralRealizer

LOGGER = logging.getLogger(__name__)
IGNORE_LABEL_ID = -100

DEFAULT_LABELS = [
    "O",
    "B-PARTY",
    "I-PARTY",
    "B-RIGHT",
    "I-RIGHT",
    "B-OBLIGATION",
    "I-OBLIGATION",
    "B-CONDITION",
    "I-CONDITION",
    "B-CONFIDENTIALITY",
    "B-INDEMNITY",
    "B-LIMITATION",
    "B-JURISDICTION",
]


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def _ensure_dataset(
    path: Path,
    generator: Callable[[], Dataset],
    name: str,
    regenerate: bool = False,
) -> None:
    if regenerate or not path.exists():
        LOGGER.info("Generating dataset '%s' at %s", name, path)
        dataset = generator()
        path.parent.mkdir(parents=True, exist_ok=True)
        dataset.save_to_disk(str(path))
    else:
        LOGGER.info("Using existing dataset '%s' at %s", name, path)


def _load_and_split(path: Path, eval_ratio: float, seed: int) -> tuple[Dataset, Dataset]:
    dataset = load_from_disk(str(path))
    size = len(dataset)
    if size < 2:
        LOGGER.warning(
            "Dataset %s has <2 rows (%d). Reusing dataset for eval.",
            path,
            size,
        )
        return dataset, dataset

    eval_count = max(1, int(round(size * eval_ratio)))
    eval_ratio_effective = min(0.5, eval_count / size)
    split = dataset.train_test_split(test_size=eval_ratio_effective, seed=seed)
    return split["train"], split["test"]


def _collect_labels(dataset: Dataset) -> list[str]:
    observed = set()
    for row in dataset:
        for tag in row["ner_tags"]:
            if isinstance(tag, str):
                observed.add(tag)

    labels: list[str] = []
    for label in DEFAULT_LABELS:
        if label not in labels:
            labels.append(label)
    for label in sorted(observed):
        if label not in labels:
            labels.append(label)
    return labels


def _tokenize_ner(
    dataset: Dataset,
    extractor: LegalBERTExtractor,
    max_length: int,
) -> Dataset:
    label2id = extractor.label2id
    fallback_label = label2id.get("O", 0)
    tokenizer = extractor.tokenizer

    def tokenize_and_align_labels(batch):
        tokenized = tokenizer(
            batch["tokens"],
            truncation=True,
            is_split_into_words=True,
            max_length=max_length,
        )

        aligned_labels = []
        for i, word_labels in enumerate(batch["ner_tags"]):
            word_ids = tokenized.word_ids(batch_index=i)
            prev_word_id = None
            label_ids = []

            for word_id in word_ids:
                if word_id is None:
                    label_ids.append(IGNORE_LABEL_ID)
                elif word_id != prev_word_id:
                    label = word_labels[word_id]
                    if isinstance(label, int):
                        label_ids.append(label)
                    else:
                        label_ids.append(label2id.get(label, fallback_label))
                else:
                    label_ids.append(IGNORE_LABEL_ID)
                prev_word_id = word_id

            aligned_labels.append(label_ids)

        tokenized["labels"] = aligned_labels
        return tokenized

    return dataset.map(
        tokenize_and_align_labels,
        batched=True,
        remove_columns=dataset.column_names,
        desc="Tokenizing NER dataset",
    )


def _tokenize_seq2seq(
    dataset: Dataset,
    tokenizer,
    source_column: str,
    target_column: str,
    prefix: str,
    max_source_length: int,
    max_target_length: int,
) -> Dataset:
    def tokenize_examples(batch):
        source = [f"{prefix}{x}" for x in batch[source_column]]
        model_inputs = tokenizer(
            source,
            max_length=max_source_length,
            truncation=True,
        )
        labels = tokenizer(
            text_target=batch[target_column],
            max_length=max_target_length,
            truncation=True,
        )
        model_inputs["labels"] = labels["input_ids"]
        return model_inputs

    return dataset.map(
        tokenize_examples,
        batched=True,
        remove_columns=dataset.column_names,
        desc=f"Tokenizing {source_column}->{target_column} dataset",
    )


def _train_ner(
    extractor: LegalBERTExtractor,
    train_dataset: Dataset,
    eval_dataset: Dataset,
    output_dir: Path,
    args: argparse.Namespace,
) -> None:
    tokenized_train = _tokenize_ner(train_dataset, extractor, args.max_ner_length)
    tokenized_eval = _tokenize_ner(eval_dataset, extractor, args.max_ner_length)
    collator = DataCollatorForTokenClassification(tokenizer=extractor.tokenizer)

    training_args = TrainingArguments(
        output_dir=str(output_dir),
        overwrite_output_dir=True,
        learning_rate=args.ner_learning_rate,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        num_train_epochs=args.epochs,
        weight_decay=args.weight_decay,
        logging_steps=args.logging_steps,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=2,
        report_to="none",
        fp16=args.fp16,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        seed=args.seed,
    )

    trainer = Trainer(
        model=extractor.model,
        args=training_args,
        train_dataset=tokenized_train,
        eval_dataset=tokenized_eval,
        tokenizer=extractor.tokenizer,
        data_collator=collator,
    )

    trainer.train()
    trainer.save_model(str(output_dir))
    extractor.tokenizer.save_pretrained(str(output_dir))


def _train_seq2seq(
    model,
    tokenizer,
    train_dataset: Dataset,
    eval_dataset: Dataset,
    output_dir: Path,
    source_column: str,
    target_column: str,
    prefix: str,
    args: argparse.Namespace,
) -> None:
    tokenized_train = _tokenize_seq2seq(
        train_dataset,
        tokenizer,
        source_column=source_column,
        target_column=target_column,
        prefix=prefix,
        max_source_length=args.max_source_length,
        max_target_length=args.max_target_length,
    )
    tokenized_eval = _tokenize_seq2seq(
        eval_dataset,
        tokenizer,
        source_column=source_column,
        target_column=target_column,
        prefix=prefix,
        max_source_length=args.max_source_length,
        max_target_length=args.max_target_length,
    )

    collator = DataCollatorForSeq2Seq(tokenizer=tokenizer, model=model)

    training_args = Seq2SeqTrainingArguments(
        output_dir=str(output_dir),
        overwrite_output_dir=True,
        learning_rate=args.seq2seq_learning_rate,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        num_train_epochs=args.epochs,
        weight_decay=args.weight_decay,
        logging_steps=args.logging_steps,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        save_total_limit=2,
        report_to="none",
        predict_with_generate=False,
        fp16=args.fp16,
        load_best_model_at_end=True,
        metric_for_best_model="eval_loss",
        greater_is_better=False,
        seed=args.seed,
    )

    trainer = Seq2SeqTrainer(
        model=model,
        args=training_args,
        train_dataset=tokenized_train,
        eval_dataset=tokenized_eval,
        tokenizer=tokenizer,
        data_collator=collator,
    )

    trainer.train()
    trainer.save_model(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train neural legal AI components")
    parser.add_argument("--datasets-dir", default="./datasets", help="Dataset directory")
    parser.add_argument("--models-dir", default="./models", help="Output model directory")

    parser.add_argument("--ner-model", default="nlpaueb/legal-bert-base-uncased")
    parser.add_argument("--seq2seq-model", default="t5-small")

    parser.add_argument("--epochs", type=float, default=3.0)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--weight-decay", type=float, default=0.01)
    parser.add_argument("--ner-learning-rate", type=float, default=2e-5)
    parser.add_argument("--seq2seq-learning-rate", type=float, default=2e-5)
    parser.add_argument("--eval-ratio", type=float, default=0.2)
    parser.add_argument("--max-ner-length", type=int, default=256)
    parser.add_argument("--max-source-length", type=int, default=256)
    parser.add_argument("--max-target-length", type=int, default=256)
    parser.add_argument("--logging-steps", type=int, default=10)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--fp16", action="store_true", help="Use mixed precision")

    parser.add_argument(
        "--regenerate-datasets",
        action="store_true",
        help="Regenerate datasets even if they already exist on disk",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate dataset pipeline only, skip model training",
    )
    return parser.parse_args()


def main() -> None:
    _setup_logging()
    args = parse_args()
    set_seed(args.seed)

    datasets_dir = Path(args.datasets_dir)
    models_dir = Path(args.models_dir)
    models_dir.mkdir(parents=True, exist_ok=True)
    datasets_dir.mkdir(parents=True, exist_ok=True)

    ner_path = datasets_dir / "legal_ner_extended"
    ir_path = datasets_dir / "ir_synth_extended"
    realizer_path = datasets_dir / "realizer_extended"

    _ensure_dataset(ner_path, generate_ner_dataset, "legal_ner_extended", args.regenerate_datasets)
    _ensure_dataset(ir_path, generate_ir_synth_dataset, "ir_synth_extended", args.regenerate_datasets)
    _ensure_dataset(realizer_path, generate_realizer_dataset, "realizer_extended", args.regenerate_datasets)

    ner_train, ner_eval = _load_and_split(ner_path, args.eval_ratio, args.seed)
    ir_train, ir_eval = _load_and_split(ir_path, args.eval_ratio, args.seed)
    realizer_train, realizer_eval = _load_and_split(realizer_path, args.eval_ratio, args.seed)

    LOGGER.info(
        "Dataset sizes | NER train=%d eval=%d | IR train=%d eval=%d | Realizer train=%d eval=%d",
        len(ner_train),
        len(ner_eval),
        len(ir_train),
        len(ir_eval),
        len(realizer_train),
        len(realizer_eval),
    )

    if args.dry_run:
        LOGGER.info("Dry run complete. No training executed.")
        return

    labels = _collect_labels(ner_train)
    extractor = LegalBERTExtractor(model_name=args.ner_model, labels=labels)
    LOGGER.info("Training NER extractor with %d labels", len(labels))
    _train_ner(
        extractor,
        ner_train,
        ner_eval,
        models_dir / "legal_bert_finetuned_extended",
        args,
    )

    synthesizer = NeuralIRSynthesizer(model_name=args.seq2seq_model)
    LOGGER.info("Training IR synthesizer")
    _train_seq2seq(
        synthesizer.model,
        synthesizer.tokenizer,
        ir_train,
        ir_eval,
        models_dir / "ir_synthesizer_finetuned_extended",
        source_column="input_text",
        target_column="target_json",
        prefix="generate IR: ",
        args=args,
    )

    realizer = NeuralRealizer(model_name=args.seq2seq_model)
    LOGGER.info("Training text realizer")
    _train_seq2seq(
        realizer.model,
        realizer.tokenizer,
        realizer_train,
        realizer_eval,
        models_dir / "realizer_finetuned_extended",
        source_column="ir_json",
        target_column="target_text",
        prefix="generate legal text: ",
        args=args,
    )

    LOGGER.info("Training completed. Models saved under %s", models_dir)


if __name__ == "__main__":
    main()
