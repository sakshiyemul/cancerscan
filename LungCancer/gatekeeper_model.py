import os
from PIL import Image
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import Dense, GlobalAveragePooling2D, Dropout
from tensorflow.keras.models import Model

# -----------------------
# Settings
# -----------------------
IMG_SIZE = (224, 224)
BATCH_SIZE = 16
EPOCHS = 20
DATASET_DIR = "gatekeeper_dataset"  # must have 2 subfolders: histopathology/, invalid/

# -----------------------
# Step 1: Clean bad/corrupted files
# -----------------------
def clean_dataset(dataset_dir):
    bad_files = []
    for root, dirs, files in os.walk(dataset_dir):
        for file in files:
            path = os.path.join(root, file)
            try:
                img = Image.open(path).convert("RGB")
                img.verify()
            except Exception as e:
                print(f"❌ Removing bad file: {path} ({e})")
                bad_files.append(path)
                os.remove(path)
    print(f"\n✅ Cleaning complete. Removed {len(bad_files)} bad files.")

clean_dataset(DATASET_DIR)

# -----------------------
# Step 2: Data Generators
# -----------------------
datagen = ImageDataGenerator(
    rescale=1./255,
    validation_split=0.2,
    rotation_range=10,
    width_shift_range=0.05,
    height_shift_range=0.05,
    zoom_range=0.1,
    horizontal_flip=True
)

train_gen = datagen.flow_from_directory(
    DATASET_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="binary",
    subset="training"
)

val_gen = datagen.flow_from_directory(
    DATASET_DIR,
    target_size=IMG_SIZE,
    batch_size=BATCH_SIZE,
    class_mode="binary",
    subset="validation"
)

print("\n📊 Dataset Summary:")
print(f"Training samples: {train_gen.samples}")
print(f"Validation samples: {val_gen.samples}")
print(f"Classes: {train_gen.class_indices}")

# -----------------------
# Step 3: Model (MobileNetV2 Transfer Learning)
# -----------------------
base = MobileNetV2(weights="imagenet", include_top=False, input_shape=(224,224,3))

# Fine-tune last 30 layers
for layer in base.layers[:-30]:
    layer.trainable = False
for layer in base.layers[-30:]:
    layer.trainable = True

x = GlobalAveragePooling2D()(base.output)
x = Dropout(0.3)(x)
x = Dense(128, activation="relu")(x)
x = Dropout(0.2)(x)
out = Dense(1, activation="sigmoid")(x)

model = Model(inputs=base.input, outputs=out)

model.compile(optimizer=tf.keras.optimizers.Adam(learning_rate=1e-4),
              loss="binary_crossentropy",
              metrics=["accuracy"])

# -----------------------
# Step 4: Training
# -----------------------
history = model.fit(
    train_gen,
    validation_data=val_gen,
    epochs=EPOCHS
)

# -----------------------
# Step 5: Save Model
# -----------------------
model.save("gatekeeper_model.h5")
print("\n✅ Gatekeeper model trained and saved as gatekeeper_model.h5")
