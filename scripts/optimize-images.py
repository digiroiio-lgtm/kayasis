#!/usr/bin/env python3
"""Proje görsellerini yayın için optimize eder.

Kaynak: locales/photos.json + photos-src/ (orijinaller, yayına gitmez).
Çıktı:  images/<slug>-640.webp, -1024.webp, -full.webp (doğal genişlik, büyütme yok).

Bir kayıtta "lossless": true varsa tam boy görsel kayıpsız WebP olur (kat planları).
"source_only": true olan kayıt yalnızca kırpma kaynağıdır, çıktı üretilmez.
Bir kayıtta "from" + "crop" varsa, o kaynak görselden [sol, üst, sağ, alt] kırpılarak
detay görseli üretilir. Yalnızca kaynağı veya ayarı değişen görseller yeniden işlenir.

Ayrıca paylaşım görseli images/og-kayasis.jpg (1200×630) OG_PHOTO'dan üretilir.

Kullanım: python3 scripts/optimize-images.py [--force]
"""
import hashlib
import json
import os
import sys

from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "photos-src")
OUT = os.path.join(ROOT, "images")
MANIFEST = os.path.join(ROOT, "locales", "photos.json")
CACHE = os.path.join(SRC, ".optimize-cache.json")
WIDTHS = (640, 1024)
QUALITY = 84
OG_PHOTO = "pool-06"  # build-locales.py HERO_PHOTO ile aynı
OG_SIZE = (1200, 630)


def load_manifest():
    with open(MANIFEST, encoding="utf-8") as f:
        return json.load(f)


def source_image(entry, by_slug):
    base = by_slug[entry["from"]] if "from" in entry else entry
    im = Image.open(os.path.join(SRC, base["src"]))
    im = ImageOps.exif_transpose(im).convert("RGB")
    if entry.get("crop"):
        im = im.crop(tuple(entry["crop"]))
    if entry.get("max_width") and im.width > entry["max_width"]:  # very large sources (4K+ boards)
        im = im.resize((entry["max_width"], round(im.height * entry["max_width"] / im.width)), Image.LANCZOS)
    return im, os.path.join(SRC, base["src"])


def save(im, path, lossless=False):
    if lossless:  # line drawings (plans): sharp lines, usually smaller than lossy
        im.save(path, "WEBP", lossless=True, quality=100, method=6)
    else:
        im.save(path, "WEBP", quality=QUALITY, method=6)


def main():
    force = "--force" in sys.argv
    data = load_manifest()
    photos = data["photos"]
    by_slug = {p["slug"]: p for p in photos}
    try:
        with open(CACHE, encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        cache = {}
    changed = False
    report = []
    for p in photos:
        if p.get("source_only"):  # yalnızca kırpma kaynağı (ör. plan panosu), yayına gitmez
            continue
        im, src_path = source_image(p, by_slug)
        with open(src_path, "rb") as f:
            key = hashlib.sha1(f.read() + json.dumps([p.get("crop"), QUALITY, WIDTHS, p.get("lossless", False), p.get("max_width")]).encode()).hexdigest()
        outs = [os.path.join(OUT, f"{p['slug']}-{w}.webp") for w in WIDTHS] + [os.path.join(OUT, f"{p['slug']}-full.webp")]
        w, h = im.size
        if p.get("width") != w or p.get("height") != h:
            p["width"], p["height"] = w, h
            changed = True
        if not force and cache.get(p["slug"]) == key and all(os.path.exists(o) for o in outs):
            continue
        for width, out in zip(WIDTHS, outs):
            if width < w:
                save(im.resize((width, round(h * width / w)), Image.LANCZOS), out, p.get("lossless", False))
            else:
                save(im, out, p.get("lossless", False))
        save(im, outs[-1], p.get("lossless", False))
        cache[p["slug"]] = key
        report.append((p["slug"], *[os.path.getsize(o) // 1024 for o in outs]))
    og = os.path.join(OUT, "og-kayasis.jpg")
    im, src_path = source_image(by_slug[OG_PHOTO], by_slug)
    with open(src_path, "rb") as f:
        key = hashlib.sha1(f.read() + json.dumps(["og", OG_SIZE]).encode()).hexdigest()
    if force or cache.get("_og") != key or not os.path.exists(og):
        ImageOps.fit(im, OG_SIZE, Image.LANCZOS, centering=(0.5, 0.55)).save(og, "JPEG", quality=86, optimize=True, progressive=True)
        cache["_og"] = key
        report.append(("og-kayasis", os.path.getsize(og) // 1024))
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=0, sort_keys=True)
    if changed:
        with open(MANIFEST, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
            f.write("\n")
    for slug, *sizes in report:
        print(f"{slug:16} " + "  ".join(f"{s:4d} KB" for s in sizes))
    print(f"{len(report)} görsel işlendi.")


if __name__ == "__main__":
    main()
