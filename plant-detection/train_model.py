#!/usr/bin/env python3
"""Train a tomato disease classifier with augmentation and transfer learning."""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_DIR = BASE_DIR / "DATASET"
DEFAULT_OUTPUT_MODEL = BASE_DIR / "Image_classify.keras"
DEFAULT_IMAGE_SIZE = 180
DEFAULT_BATCH_SIZE = 32
EXPECTED_CLASS_NAMES = [
    "Early_blight_tomato",
    "Healthy_tomato",
    "Powdery_mildew_tomato",
    "Yellow_leaf_curl_virus_tomato",
]


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR, help="Folder containing train/valid/test")
    parser.add_argument("--output-model", type=Path, default=DEFAULT_OUTPUT_MODEL, help="Path to save the .keras model")
    parser.add_argument("--epochs", type=int, default=10, help="Initial training epochs")
    parser.add_argument("--fine-tune-epochs", type=int, default=10, help="Fine-tuning epochs")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE, help="Batch size")
    parser.add_argument("--image-size", type=int, default=DEFAULT_IMAGE_SIZE, help="Square input size")
    parser.add_argument("--no-fine-tune", action="store_true", help="Skip the fine-tuning phase")
    return parser.parse_args(argv)


def load_tensorflow():
    import tensorflow as tf

    return tf


def build_datasets(data_dir: Path, image_size: int, batch_size: int):
    tf = load_tensorflow()
    train_dir = data_dir / "train"
    val_dir = data_dir / "valid"
    test_dir = data_dir / "test"

    train_ds = tf.keras.utils.image_dataset_from_directory(
        train_dir,
        shuffle=True,
        image_size=(image_size, image_size),
        batch_size=batch_size,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        val_dir,
        shuffle=False,
        image_size=(image_size, image_size),
        batch_size=batch_size,
    )
    test_ds = tf.keras.utils.image_dataset_from_directory(
        test_dir,
        shuffle=False,
        image_size=(image_size, image_size),
        batch_size=batch_size,
    )

    class_names = list(train_ds.class_names)

    if class_names != EXPECTED_CLASS_NAMES:
        raise RuntimeError(
            f"Unexpected class order: {class_names}. Expected {EXPECTED_CLASS_NAMES}."
        )

    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.cache().prefetch(buffer_size=autotune)
    val_ds = val_ds.cache().prefetch(buffer_size=autotune)
    test_ds = test_ds.cache().prefetch(buffer_size=autotune)
    return tf, train_ds, val_ds, test_ds, class_names


def compute_class_weights(train_ds) -> dict[int, float]:
    counts = Counter()
    for _, labels in train_ds:
        for label in labels.numpy().tolist():
            counts[int(label)] += 1

    total = sum(counts.values())
    class_count = len(counts)
    return {index: total / (class_count * count) for index, count in counts.items()}


def build_model(tf, image_size: int, num_classes: int):
    from tensorflow.keras import layers

    data_augmentation = tf.keras.Sequential(
        [
            layers.RandomFlip("horizontal"),
            layers.RandomRotation(0.1),
            layers.RandomZoom(0.1),
            layers.RandomTranslation(0.05, 0.05),
        ],
        name="augmentation",
    )

    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(image_size, image_size, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=(image_size, image_size, 3))
    x = layers.Rescaling(1.0 / 127.5, offset=-1)(inputs)
    x = data_augmentation(x)
    x = base_model(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.2)(x)
    x = layers.Dense(128, activation="relu")(x)
    outputs = layers.Dense(num_classes)(x)

    return tf.keras.Model(inputs, outputs), base_model


def train(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    if not args.data_dir.exists():
        print(f"Data directory not found: {args.data_dir}", file=sys.stderr)
        return 1

    tf, train_ds, val_ds, test_ds, class_names = build_datasets(
        args.data_dir,
        args.image_size,
        args.batch_size,
    )

    model, base_model = build_model(tf, args.image_size, len(class_names))
    class_weights = compute_class_weights(train_ds)

    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss=tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True),
        metrics=["accuracy"],
    )

    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(args.output_model),
            monitor="val_accuracy",
            save_best_only=True,
            save_weights_only=False,
        ),
        tf.keras.callbacks.EarlyStopping(
            monitor="val_accuracy",
            patience=5,
            restore_best_weights=True,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.2,
            patience=2,
            min_lr=1e-6,
        ),
    ]

    print("Starting feature-extraction training...")
    model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=args.epochs,
        class_weight=class_weights,
        callbacks=callbacks,
    )

    if not args.no_fine_tune:
        print("Starting fine-tuning...")
        base_model.trainable = True
        fine_tune_at = max(len(base_model.layers) - 30, 0)
        for layer in base_model.layers[:fine_tune_at]:
            layer.trainable = False

        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=1e-5),
            loss=tf.keras.losses.SparseCategoricalCrossentropy(from_logits=True),
            metrics=["accuracy"],
        )
        model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=args.fine_tune_epochs,
            class_weight=class_weights,
            callbacks=callbacks,
        )

    test_loss, test_accuracy = model.evaluate(test_ds, verbose=0)
    print(f"Test loss: {test_loss:.4f}")
    print(f"Test accuracy: {test_accuracy:.4f}")

    model.save(args.output_model)
    metadata_path = args.output_model.with_suffix(".classes.json")
    metadata_path.write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    print(f"Saved model to {args.output_model}")
    print(f"Saved class names to {metadata_path}")
    return 0


if __name__ == "__main__":
    sys.exit(train())
