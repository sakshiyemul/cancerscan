import os, requests
from ddgs import DDGS  # new package name

OUT_DIR = "gatekeeper_dataset/invalid"
os.makedirs(OUT_DIR, exist_ok=True)

queries = [
"charts and graphs"
]
limit_per_query = 20  # keep lower to avoid rate limit

with DDGS() as ddgs:
    for q in queries:
        print(f"🔎 Searching {q} images...")
        try:
            results = list(ddgs.images(q, max_results=limit_per_query))
            for i, r in enumerate(results):
                try:
                    img_url = r["image"]
                    img_data = requests.get(img_url, timeout=10).content
                    fname = os.path.join(OUT_DIR, f"{q}_{i}.jpg")
                    with open(fname, "wb") as f:
                        f.write(img_data)
                except Exception as e:
                    print(f"❌ Failed {q}-{i}: {e}")
        except Exception as e:
            print(f"⚠️ Skipped {q} due to rate limit: {e}")

print("✅ Download finished: invalid images saved in gatekeeper_dataset/invalid")
