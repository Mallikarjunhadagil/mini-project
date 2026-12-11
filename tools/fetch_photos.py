"""Download royalty-free farm photographs for the Farm Connect landing page, with the photographer's credit.

    1. Get a free key at https://www.pexels.com/api/ and put it in .env as   PEXELS_API_KEY=your-key
    2. python tools/fetch_photos.py            (only fills slots that are still empty)
       python tools/fetch_photos.py --refresh  (replace all)

Photos come from Pexels (free licence, no attribution required but we record it anyway). The script saves each
picture in static/farmconnect/photos/, writes photos.json, and the credits appear on /farmconnect/photo-credits.
You can also skip this and drop your own images in that folder; edit photos.json to match (see README)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests  # noqa: E402

import config  # noqa: E402  (loads .env)
from farmconnect.photos import DIR, SLOTS  # noqa: E402


def main():
    key = os.getenv("PEXELS_API_KEY", "").strip()
    if not key:
        sys.exit("Set PEXELS_API_KEY in your .env file first (free key: https://www.pexels.com/api/).")
    os.makedirs(DIR, exist_ok=True)
    manifest_path = os.path.join(DIR, "photos.json")
    try:
        manifest = json.load(open(manifest_path, encoding="utf-8"))
    except (OSError, ValueError):
        manifest = {}
    used = {m.get("pexels_id") for m in manifest.values()}
    refresh = "--refresh" in sys.argv
    for slot, (desc, query) in SLOTS.items():
        have = manifest.get(slot)
        if have and not refresh and os.path.exists(os.path.join(DIR, have.get("file", "?"))):
            print(f"{slot}: already there")
            continue
        try:
            r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key},
                             params={"query": query, "per_page": 15, "orientation": "landscape"}, timeout=20)
            r.raise_for_status()
            photos = r.json().get("photos", [])
        except (requests.RequestException, ValueError) as exc:
            print(f"{slot}: search failed ({exc})")
            continue
        pick = next((p for p in photos if p["id"] not in used), None)      # a different picture for every slot
        if not pick:
            print(f"{slot}: nothing found for '{query}'")
            continue
        used.add(pick["id"])
        fname = f"{slot}.jpg"
        try:
            img = requests.get(pick["src"]["large2x"], timeout=40)
            img.raise_for_status()
            with open(os.path.join(DIR, fname), "wb") as fh:
                fh.write(img.content)
        except requests.RequestException as exc:
            print(f"{slot}: download failed ({exc})")
            continue
        manifest[slot] = {"file": fname, "alt": pick.get("alt") or desc, "credit": pick["photographer"],
                          "credit_url": pick["photographer_url"], "source": "Pexels", "source_url": pick["url"], "pexels_id": pick["id"]}
        print(f"{slot}: saved ({pick['photographer']})")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False)
    print("Done. Check the pictures look right, then open /farmconnect.")


if __name__ == "__main__":
    main()
