import os
import requests
import random
from io import BytesIO
from PIL import Image

OUT_DIR = "gatekeeper_dataset/invalid"
NUM_INVALID = 100

INVALID_URLS = [
    "https://picsum.photos/256/256",   # random nature
    "https://upload.wikimedia.org/wikipedia/commons/6/69/Purple_background.png",
    "https://picsum.photos/id/1011/256/256", # forest
    "https://picsum.photos/id/1027/256/256", # river
    "https://picsum.photos/id/1005/256/256", # person
    "https://picsum.photos/id/1069/256/256", # abstract
]

os.makedirs(OUT_DIR, exist_ok=True)

for i in range(NUM_INVALID):
    url = random.choice(INVALID_URLS)
    try:
        resp = requests.get(url, timeout=10)
        img = Image.open(BytesIO(resp.content)).convert("RGB")
        img = img.resize((256, 256))
        img.save(os.path.join(OUT_DIR, f"invalid_{i}.jpg"))
        print(f"[INFO] Saved invalid_{i}.jpg")
    except Exception as e:
        print(f"[WARN] Failed for {url}: {e}")
