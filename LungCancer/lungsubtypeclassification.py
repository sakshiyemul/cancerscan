"""
train_lcscnet_full_fixed.py
Fixed robust implementation of LCSCNet for 2-class lung subtype classification (ACA vs SCC).
Includes a stable Macenko stain normalization and safe precompute/cache logic.
"""

import os
import random
import math
import json
from glob import glob
from tqdm import tqdm
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt
import cv2
from numpy.linalg import svd, pinv

import tensorflow as tf
from tensorflow.keras import layers, models, callbacks, optimizers, losses, utils

# ---------- CONFIG (change only here) ----------
DATA_DIR = r"E:\capstone-project\LungCancer\SubtypeClassificationDataset\lung_image_set\lung_image_sets"
MODEL_OUT = r"./models_lcscnet_full"
os.makedirs(MODEL_OUT, exist_ok=True)

CLASS_NAMES = ["lung_aca", "lung_scc"]
IMG_SIZE = (224, 224)         # must match your UI
BATCH_SIZE = 16
EPOCHS = 40
NUM_FOLDS = 5
SEED = 42

USE_STAIN_NORMALIZATION = True
PRECOMPUTE_NORMALIZED = True   # if True -> writes normalized images to cache_dir (faster train)
CACHE_DIR = r"./normalized_cache"
os.makedirs(CACHE_DIR, exist_ok=True)

USE_UNET_ROI = False           # enable only if you have ROI masks or want to pretrain segmentation
MIXED_PRECISION = False       # set True if you have a modern GPU + TF2.4+ for speed

AUTOTUNE = tf.data.AUTOTUNE
# ----------------------------

# reproducibility
random.seed(SEED)
np.random.seed(SEED)
tf.random.set_seed(SEED)

if MIXED_PRECISION:
    from tensorflow.keras.mixed_precision import set_global_policy
    set_global_policy('mixed_float16')
    print("Mixed precision enabled")

# ---------- Utility: Build dataframe ----------
def build_dataframe(data_dir, class_names):
    rows = []
    for lbl in class_names:
        folder = os.path.join(data_dir, lbl)
        if not os.path.isdir(folder):
            raise FileNotFoundError(f"Expected folder for class '{lbl}' not found at {folder}")
        files = sorted(glob(os.path.join(folder, "*")))
        for f in files:
            if os.path.isfile(f):
                rows.append({'filepath': f, 'label': lbl})
    df = pd.DataFrame(rows)
    df = df.sample(frac=1, random_state=SEED).reset_index(drop=True)
    return df

df = build_dataframe(DATA_DIR, CLASS_NAMES)
print("Total images:", len(df))
print(df['label'].value_counts())

# --------------------------
# Stable Macenko stain normalization (safe)
# --------------------------
def rgb2od(I):
    I = I.astype(np.float32)
    I[I == 0] = 1.0
    return -np.log((I + 1.0) / 255.0 + 1e-8)

def od2rgb(OD):
    # OD shape: (3,N) or (N,3)
    arr = np.exp(-OD)
    arr = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    return arr

def get_stain_matrix_safe(I):
    # I: uint8 HxWx3 (RGB)
    OD = rgb2od(I).reshape(-1, 3)
    # remove background
    mask = np.linalg.norm(OD, axis=1) > 0.15
    OD = OD[mask]
    if OD.shape[0] < 100:
        return None
    # SVD / PCA to get top 2 directions
    _, _, Vt = svd(OD, full_matrices=False)
    # Vt shape: (3,3) -> take first 2 rows -> (2,3) -> transpose to (3,2)
    V = Vt[:2].T
    return V  # shape (3,2)

def normalize_macenko(img, target_stain=None, alpha=99):
    """
    img: RGB uint8 HxWx3
    returns RGB uint8 HxWx3 normalized
    """
    try:
        img_small = cv2.resize(img, (IMG_SIZE[1], IMG_SIZE[0]), interpolation=cv2.INTER_AREA)
        M = get_stain_matrix_safe(img_small)
        if M is None:
            return img_small
        # compute OD and concentrations
        OD = rgb2od(img_small).reshape(-1, 3).T  # 3 x N
        # pseudo-inverse to get concentrations (2 x N)
        C = np.dot(pinv(M), OD)  # shape (2, N)
        # normalize concentrations by percentile
        maxC = np.percentile(C, alpha, axis=1)
        maxC[maxC == 0] = 1.0
        Cn = C / maxC[:, None]
        # use a fixed target stain matrix (empirical H&E)
        # target is 3x2 (columns are stain vectors)
        target = np.array([[0.65, 0.07],
                           [0.70, 0.99],
                           [0.29, 0.11]], dtype=np.float32)  # shape (3,2)
        # reconstruct OD
        OD_hat = target.dot(Cn)  # 3 x N
        img_hat = np.exp(-OD_hat.T).reshape(img_small.shape) * 255.0
        img_hat = np.clip(img_hat, 0, 255).astype(np.uint8)
        return img_hat
    except Exception as e:
        # fallback: return resized original
        return cv2.resize(img, (IMG_SIZE[1], IMG_SIZE[0]), interpolation=cv2.INTER_AREA)

# --------------------------
# Precompute normalized images (if enabled)
# --------------------------
if USE_STAIN_NORMALIZATION and PRECOMPUTE_NORMALIZED:
    print("Precomputing stain-normalized images to:", CACHE_DIR)
    # deterministic naming: idx_originalname.ext
    for idx, row in tqdm(df.iterrows(), total=len(df)):
        src = row['filepath']
        basename = os.path.basename(src)
        dst_name = os.path.join(CACHE_DIR, f"{idx}_{basename}")
        if os.path.exists(dst_name):
            continue
        img = cv2.imread(src)
        if img is None:
            print("Warning: failed reading", src)
            continue
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        try:
            norm = normalize_macenko(img)
        except Exception:
            norm = cv2.resize(img, (IMG_SIZE[1], IMG_SIZE[0]), interpolation=cv2.INTER_AREA)
        # write as BGR (cv2)
        cv2.imwrite(dst_name, cv2.cvtColor(norm, cv2.COLOR_RGB2BGR))
    # replace filepaths in dataframe to point to cache (ordered)
    cached_files = sorted(glob(os.path.join(CACHE_DIR, "*")))
    if len(cached_files) >= len(df):
        # map by idx: df index -> cached file with matching prefix
        cached_map = {}
        for p in cached_files:
            try:
                idx_str = os.path.basename(p).split("_")[0]
                idx_i = int(idx_str)
                cached_map[idx_i] = p
            except:
                continue
        new_paths = []
        for i in range(len(df)):
            if i in cached_map:
                new_paths.append(cached_map[i])
            else:
                # fallback to original path if cache missing
                new_paths.append(df.loc[i, 'filepath'])
        df['filepath'] = new_paths
    else:
        print("Warning: cached files count mismatch; continuing with originals")

# ---------- Model: LCSCNet (deep, matches paper style) ----------
def conv_block(x, filters, kernel=(3,3), pool=True, dropout=0.0):
    x = layers.SeparableConv2D(filters, kernel, padding='same', use_bias=False)(x)
    x = layers.Activation('relu')(x)
    x = layers.BatchNormalization()(x)
    if pool:
        x = layers.AveragePooling2D((2,2))(x)
    if dropout > 0:
        x = layers.Dropout(dropout)(x)
    return x

def build_lcscnet(input_shape=(224,224,3), num_classes=2):
    inp = layers.Input(shape=input_shape)
    x = inp
    channels = [32, 64, 96, 128, 192, 256]  # 6 blocks like the paper
    for i, ch in enumerate(channels):
        dr = 0.25 if i >= 3 else 0.0
        x = conv_block(x, ch, pool=True, dropout=dr)
    # global features
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dense(512, activation='relu')(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.4)(x)
    x = layers.Dense(256, activation='relu')(x)
    x = layers.BatchNormalization()(x)
    x = layers.Dropout(0.3)(x)
    out = layers.Dense(num_classes, activation='softmax', dtype='float32')(x)  # ensure float32 output
    model = models.Model(inputs=inp, outputs=out, name='LCSCNet_full')
    return model

# ---------- Data pipeline (tf.data) ----------
le = LabelEncoder()
df['label_enc'] = le.fit_transform(df['label'])

# augmentations (Keras-level and albumentations optional)
try:
    import albumentations as A
    alb_aug = A.Compose([
        A.RandomRotate90(),
        A.Flip(),
        A.Transpose(),
        A.OneOf([A.GridDistortion(), A.ElasticTransform(alpha=1)], p=0.2),
        A.RandomBrightnessContrast(p=0.3),
        A.ShiftScaleRotate(shift_limit=0.06, scale_limit=0.06, rotate_limit=10, p=0.5),
    ])
    USE_ALB = True
except Exception:
    print("Albumentations not installed; continuing without it.")
    USE_ALB = False

def read_image(path, apply_norm=False):
    img = cv2.imread(path)
    if img is None:
        raise RuntimeError("Failed reading " + path)
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    # if precomputed cache exists, it's already resized; otherwise resize here
    img = cv2.resize(img, (IMG_SIZE[1], IMG_SIZE[0]), interpolation=cv2.INTER_AREA)
    if USE_STAIN_NORMALIZATION and (not PRECOMPUTE_NORMALIZED) and apply_norm:
        img = normalize_macenko(img)
    return img

def preprocess_for_model(img):
    img = img.astype(np.float32) / 255.0
    return img

def tf_generator(filepaths, labels, augment=False):
    def gen():
        for fp, lb in zip(filepaths, labels):
            img = read_image(fp, apply_norm=not PRECOMPUTE_NORMALIZED)
            if augment and USE_ALB:
                data = alb_aug(image=img)
                img = data['image']
            img = preprocess_for_model(img)
            yield img, np.int32(lb)
    return gen

def make_tf_dataset(filepaths, labels, augment=False, batch_size=16, shuffle=False):
    ds = tf.data.Dataset.from_generator(tf_generator(filepaths, labels, augment=augment),
                                        output_signature=(
                                            tf.TensorSpec(shape=(IMG_SIZE[0], IMG_SIZE[1], 3), dtype=tf.float32),
                                            tf.TensorSpec(shape=(), dtype=tf.int32),
                                        ))
    if shuffle:
        ds = ds.shuffle(buffer_size=1024, seed=SEED)
    ds = ds.batch(batch_size).prefetch(AUTOTUNE)
    return ds

# ---------- Training loop: Stratified K-Fold ----------
skf = StratifiedKFold(n_splits=NUM_FOLDS, shuffle=True, random_state=SEED)

fold = 1
all_fold_reports = []
for train_idx, val_idx in skf.split(df['filepath'], df['label_enc']):
    print(f"\n===== Fold {fold}/{NUM_FOLDS} =====")
    train_paths = df.loc[train_idx, 'filepath'].values
    train_labels = df.loc[train_idx, 'label_enc'].values
    val_paths = df.loc[val_idx, 'filepath'].values
    val_labels = df.loc[val_idx, 'label_enc'].values

    # class weight
    unique, counts = np.unique(train_labels, return_counts=True)
    class_weights = {int(u): float(max(counts)/c) for u, c in zip(unique, counts)}
    print("class weights:", class_weights)

    train_ds = make_tf_dataset(train_paths, train_labels, augment=True, batch_size=BATCH_SIZE, shuffle=True)
    val_ds = make_tf_dataset(val_paths, val_labels, augment=False, batch_size=BATCH_SIZE, shuffle=False)

    model = build_lcscnet(input_shape=(IMG_SIZE[0], IMG_SIZE[1], 3), num_classes=len(CLASS_NAMES))
    model.compile(optimizer=optimizers.Adam(learning_rate=1e-4),
                  loss=losses.SparseCategoricalCrossentropy(),
                  metrics=['accuracy'])

    # callbacks
    ckpt_path = os.path.join(MODEL_OUT, f"lcscnet_fold{fold}.h5")
    cb = [
        callbacks.ModelCheckpoint(ckpt_path, monitor='val_accuracy', save_best_only=True, verbose=1),
        callbacks.ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=3, verbose=1),
        callbacks.EarlyStopping(monitor='val_loss', patience=8, restore_best_weights=True, verbose=1),
        callbacks.CSVLogger(os.path.join(MODEL_OUT, f"fold{fold}_training_log.csv"))
    ]

    history = model.fit(train_ds, validation_data=val_ds, epochs=EPOCHS, callbacks=cb, class_weight=class_weights)

    # load best weights and evaluate
    if os.path.exists(ckpt_path):
        model.load_weights(ckpt_path)

    # predict on validation set deterministically
    y_true = []
    y_pred = []
    for x_batch, y_batch in val_ds.unbatch().batch(1):
        pred = model.predict(x_batch, verbose=0)
        y_pred.append(int(np.argmax(pred, axis=1)[0]))
        y_true.append(int(y_batch.numpy()[0]))

    report = classification_report(y_true, y_pred, target_names=CLASS_NAMES, digits=4, zero_division=0)
    print("Classification Report:\n", report)
    cm = confusion_matrix(y_true, y_pred)
    print("Confusion matrix:\n", cm)

    all_fold_reports.append({'fold': fold, 'report': report, 'confusion_matrix': cm.tolist()})

    # persist fold metadata
    with open(os.path.join(MODEL_OUT, f"fold{fold}_meta.json"), 'w') as fh:
        json.dump({'class_weights': class_weights, 'train_count': len(train_paths), 'val_count': len(val_paths)}, fh, indent=2)

    fold += 1
    # free memory
    tf.keras.backend.clear_session()

# Save summary
with open(os.path.join(MODEL_OUT, "all_fold_reports.json"), 'w') as fh:
    json.dump(all_fold_reports, fh, indent=2)

print("Training complete. Models and logs saved to:", MODEL_OUT)
