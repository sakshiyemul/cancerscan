# ==========================================
# Lung Cancer Subtype Classification (Transfer Learning)
# Uses pre-trained detection model to classify subtypes (ACA vs SCC)
# ==========================================

import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras import layers, models
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau
import os

# -----------------------
# CONFIG
# -----------------------
# Point to the subtype dataset
DATA_DIR = r"SubtypeClassificationDataset\lung_image_set\lung_image_sets"
PRETRAINED_MODEL_PATH = "lung_cancer_model_updated.h5"
MODEL_SAVE_PATH = "subtype_model_improved.h5"

IMG_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS = 20   # Increased slightly for fine-tuning
LEARNING_RATE = 1e-4 # Lower learning rate for fine-tuning

# -----------------------
# DATA GENERATOR
# -----------------------
datagen = ImageDataGenerator(
    rescale=1./255,
    validation_split=0.2,
    rotation_range=20,
    zoom_range=0.2,
    width_shift_range=0.1,
    height_shift_range=0.1,
    shear_range=0.1,
    horizontal_flip=True,
    fill_mode='nearest'
)

print(f"Loading data from: {DATA_DIR}")

train_gen = datagen.flow_from_directory(
    DATA_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical', # Changed to categorical for ACA vs SCC (2 classes)
    subset='training',
    shuffle=True,
    seed=42
)

val_gen = datagen.flow_from_directory(
    DATA_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode='categorical', # Changed to categorical
    subset='validation',
    shuffle=False
)

print("Class mapping:", train_gen.class_indices)

# -----------------------
# MODEL CREATION (Transfer Learning)
# -----------------------

def build_transfer_model():
    if not os.path.exists(PRETRAINED_MODEL_PATH):
        raise FileNotFoundError(f"Pre-trained model not found at {PRETRAINED_MODEL_PATH}")
    
    print(f"Loading pre-trained model: {PRETRAINED_MODEL_PATH}")
    # Load the entire pre-trained detection model
    old_model = tf.keras.models.load_model(PRETRAINED_MODEL_PATH)
    
    # We want to keep the feature extraction part (MobileNetV2 base)
    # The structure of old_model is roughly: Sequential([MobileNetV2, GlobalAvgPool, Dense, Dropout, Dense(1)])
    
    # Let's extract the base model (MobileNetV2) from the sequential model
    # Assuming old_model.layers[0] is the base_model (MobileNetV2)
    base_model = old_model.layers[0]
    
    # Freeze the base model layers
    base_model.trainable = False 
    
    # Create new model
    model = models.Sequential([
        base_model,
        layers.GlobalAveragePooling2D(),
        layers.Dense(128, activation='relu'),
        layers.Dropout(0.4),
        layers.Dense(2, activation='softmax') # 2 classes: ACA, SCC
    ])
    
    return model

model = build_transfer_model()

model.compile(
    optimizer=tf.keras.optimizers.Adam(learning_rate=LEARNING_RATE),
    loss='categorical_crossentropy',
    metrics=['accuracy']
)

model.summary()

# -----------------------
# CALLBACKS
# -----------------------
callbacks = [
    ModelCheckpoint(MODEL_SAVE_PATH, monitor='val_accuracy', save_best_only=True, verbose=1),
    EarlyStopping(monitor='val_loss', patience=6, restore_best_weights=True, verbose=1),
    ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=3, verbose=1, min_lr=1e-6)
]

# -----------------------
# TRAIN
# -----------------------
print("Starting training...")
history = model.fit(
    train_gen,
    validation_data=val_gen,
    epochs=EPOCHS,
    callbacks=callbacks
)

print("Training Complete. Model saved as:", MODEL_SAVE_PATH)

