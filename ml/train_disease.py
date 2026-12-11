"""Train the plant disease CNN (MobileNetV2 transfer learning) on the PlantVillage dataset.

1. Download PlantVillage (for example from Kaggle: "PlantVillage Dataset" or "New Plant Diseases
   Dataset"). Point this script at the folder that DIRECTLY contains one sub-folder per class:
       PlantVillage/color/Tomato___Late_blight/img001.jpg
       PlantVillage/color/Potato___healthy/img002.jpg      ->  use  .../PlantVillage/color
   (for the "New Plant Diseases" download, use its  train  folder).
2. Install TensorFlow once:   pip install -r requirements-disease.txt     (Python 3.10 - 3.12)
3. Run:
       python ml/train_disease.py path/to/PlantVillage/color --max-per-class 300 --epochs 4
   --max-per-class keeps the run short on a laptop (300 images x 38 classes is about 15 minutes on a CPU).
   Leave it out to train on every image (best accuracy, several hours on a CPU, fast on a GPU).
4. It writes models/disease_model.keras, models/disease_classes.json and models/disease_meta.json.
   Restart the web app and the Disease Detection page switches from demo mode to the real model.
"""
import argparse
import json
import os
import random
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402

IMG_SIZE = 224  # must match services/disease.py
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}


def list_images(data_dir, max_per_class=None, seed=42):
    """Read a one-folder-per-class layout. Returns (paths, labels, class_names). Plain Python, no TensorFlow."""
    if not os.path.isdir(data_dir):
        raise SystemExit(f"Folder not found: {data_dir}")
    class_names = sorted(d for d in os.listdir(data_dir) if os.path.isdir(os.path.join(data_dir, d)))
    rng = random.Random(seed)
    paths, labels = [], []
    for idx, cls in enumerate(class_names):
        folder = os.path.join(data_dir, cls)
        files = sorted(f for f in os.listdir(folder) if os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS)
        rng.shuffle(files)
        if max_per_class:
            files = files[:max_per_class]
        paths.extend(os.path.join(folder, f) for f in files)
        labels.extend([idx] * len(files))

    with_images = {labels[i] for i in range(len(labels))}
    if len(with_images) < 2:
        hint = ""
        if class_names and any(n.lower() in ("color", "grayscale", "segmented", "train", "valid") for n in class_names):
            hint = f' It looks like the class folders are one level deeper, e.g. "{os.path.join(data_dir, class_names[0])}".'
        raise SystemExit("Could not find at least two class folders containing images in "
                         f'"{data_dir}".{hint}')
    return paths, labels, class_names


def split_train_val(paths, labels, val_fraction=0.2, seed=42):
    """Stratified split: every class contributes val_fraction of its images to validation."""
    rng = random.Random(seed)
    by_class = {}
    for p, y in zip(paths, labels):
        by_class.setdefault(y, []).append(p)
    train, val = ([], []), ([], [])
    for y, files in sorted(by_class.items()):
        rng.shuffle(files)
        n_val = max(1, round(len(files) * val_fraction)) if len(files) > 1 else 0
        for target, chunk in ((val, files[:n_val]), (train, files[n_val:])):
            target[0].extend(chunk)
            target[1].extend([y] * len(chunk))
    return train, val


def make_dataset(paths, labels, training, batch_size):
    import tensorflow as tf

    ds = tf.data.Dataset.from_tensor_slices((paths, labels))
    if training:
        ds = ds.shuffle(len(paths), seed=42, reshuffle_each_iteration=True)

    def load(path, label):
        img = tf.io.decode_image(tf.io.read_file(path), channels=3, expand_animations=False)
        img = tf.image.resize(img, (IMG_SIZE, IMG_SIZE))
        return img, label

    return ds.map(load, num_parallel_calls=tf.data.AUTOTUNE).batch(batch_size).prefetch(tf.data.AUTOTUNE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir", help="folder containing one sub-folder per class")
    ap.add_argument("--epochs", type=int, default=4)
    ap.add_argument("--finetune-epochs", type=int, default=2)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--max-per-class", type=int, default=None, help="use at most this many images per class (faster)")
    args = ap.parse_args()

    paths, labels, class_names = list_images(args.data_dir, args.max_per_class)
    (tr_paths, tr_labels), (va_paths, va_labels) = split_train_val(paths, labels)
    print(f"{len(class_names)} classes, {len(tr_paths)} training images, {len(va_paths)} validation images")

    try:
        import tensorflow as tf
        from tensorflow import keras
        from tensorflow.keras import layers
    except ImportError:
        raise SystemExit("TensorFlow is not installed. Run:  pip install -r requirements-disease.txt  "
                         "(needs Python 3.10 - 3.12)")

    train_ds = make_dataset(tr_paths, tr_labels, True, args.batch_size)
    val_ds = make_dataset(va_paths, va_labels, False, args.batch_size)

    augment = keras.Sequential([
        layers.RandomFlip("horizontal_and_vertical"),
        layers.RandomRotation(0.15),
        layers.RandomZoom(0.15),
        layers.RandomContrast(0.15),
    ])

    base = keras.applications.MobileNetV2(input_shape=(IMG_SIZE, IMG_SIZE, 3), include_top=False, weights="imagenet")
    base.trainable = False

    # Pixel scaling lives inside the model, so inference can pass raw 0-255 pixels.
    inputs = keras.Input(shape=(IMG_SIZE, IMG_SIZE, 3))
    x = augment(inputs)
    x = layers.Rescaling(1 / 127.5, offset=-1)(x)
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(len(class_names), activation="softmax")(x)
    model = keras.Model(inputs, outputs)

    model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(train_ds, validation_data=val_ds, epochs=args.epochs)

    if args.finetune_epochs > 0:
        base.trainable = True
        for layer in base.layers[:-30]:
            layer.trainable = False
        model.compile(optimizer=keras.optimizers.Adam(1e-5), loss="sparse_categorical_crossentropy", metrics=["accuracy"])
        model.fit(train_ds, validation_data=val_ds, epochs=args.finetune_epochs)

    _loss, acc = model.evaluate(val_ds, verbose=0)
    print(f"Validation accuracy: {acc * 100:.1f}%")

    os.makedirs(config.MODEL_DIR, exist_ok=True)
    model.save(os.path.join(config.MODEL_DIR, "disease_model.keras"))
    with open(os.path.join(config.MODEL_DIR, "disease_classes.json"), "w", encoding="utf-8") as fh:
        json.dump(class_names, fh, indent=2)
    with open(os.path.join(config.MODEL_DIR, "disease_meta.json"), "w", encoding="utf-8") as fh:
        json.dump({"val_accuracy": round(float(acc) * 100, 1), "classes": len(class_names),
                   "train_images": len(tr_paths), "val_images": len(va_paths),
                   "trained_at": datetime.now().isoformat(timespec="minutes"), "tensorflow": tf.__version__}, fh, indent=2)
    print("Saved models/disease_model.keras, disease_classes.json and disease_meta.json")


if __name__ == "__main__":
    main()
