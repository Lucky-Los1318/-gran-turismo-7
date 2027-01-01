import json
import re
from pathlib import Path
from urllib.parse import urljoin
import requests
from bs4 import BeautifulSoup

BASE = "https://gran-turismo.com"
HEADERS = {"User-Agent": "Mozilla/5.0"}
OUT = Path("data")
OUT.mkdir(exist_ok=True)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def sync_cars_and_brands():
    url = f"{BASE}/sg/gt7/carlist/"
    html = requests.get(url, headers=HEADERS, timeout=30).text
    soup = BeautifulSoup(html, "html.parser")
    cars = []
    brands = {}

    for item in soup.select("a[href*='/gt7/carlist/id/']"):
        lines = [s.strip() for s in item.stripped_strings if s.strip()]
        if len(lines) < 2:
            continue
        brand, name = lines[0], lines[1]
        b_slug = slugify(brand)
        brands[b_slug] = {
            "slug": b_slug,
            "name": brand,
            "logo": f"assets/logos/{b_slug}.svg",
        }
        joined = " ".join(lines)
        pp_match = re.search(r"(\d+(?:\.\d+)?)\s*PP", joined)
        cat_match = re.search(r"\b(Gr\.[1234BX])\b", joined)
        img = item.find("img")
        img_src = (
            urljoin(BASE, img["src"])
            if img and img.get("src")
            else f"assets/cars/{slugify(name)}.webp"
        )
        cars.append({
            "id": slugify(f"{brand}-{name}"),
            "name": name if name.lower().startswith(brand.lower()) else f"{brand} {name}",
            "brand_slug": b_slug,
            "class": cat_match.group(1) if cat_match else "Road",
            "drivetrain": "FR",
            "stock_pp": float(pp_match.group(1)) if pp_match else 0,
            "image": img_src,
            "min_ride_height_mm": {"front": 60, "rear": 65},
            "base_downforce": {"front": 200, "rear": 300},
        })

    (OUT / "brands.json").write_text(
        json.dumps(sorted(brands.values(), key=lambda x: x["name"]), indent=2),
        encoding="utf-8",
    )
    (OUT / "cars.json").write_text(
        json.dumps(sorted(cars, key=lambda x: x["stock_pp"], reverse=True), indent=2),
        encoding="utf-8",
    )
    return len(brands), len(cars)


def sync_tracks():
    url = f"{BASE}/sg/gt7/tracklist/"
    html = requests.get(url, headers=HEADERS, timeout=30).text
    soup = BeautifulSoup(html, "html.parser")
    tracks = []
    seen = set()

    for item in soup.select("a[href*='/gt7/tracklist/']"):
        lines = [s.strip() for s in item.stripped_strings if s.strip()]
        if not lines:
            continue
        venue = lines[0]
        layout = lines[1] if len(lines) > 1 else "Full Course"
        tid = slugify(f"{venue}-{layout}")
        if tid in seen:
            continue
        seen.add(tid)
        tracks.append({
            "id": tid,
            "venue": venue,
            "layout": layout,
            "archetype": "bumpy_kerb" if "rburgring" in venue.lower() else "technical",
            "base_top_speed_kmh": 285,
        })

    (OUT / "tracks.json").write_text(json.dumps(tracks, indent=2), encoding="utf-8")
    return len(tracks)


if __name__ == "__main__":
    b_count, c_count = sync_cars_and_brands()
    t_count = sync_tracks()
    print(f"Synced {b_count} brands, {c_count} cars, and {t_count} tracks")
