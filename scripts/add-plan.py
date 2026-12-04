#!/usr/bin/env python3
"""Bir kat planı / vaziyet planı görselini siteye ekler.

Kullanım:
  python3 scripts/add-plan.py public/<dosya>.png <slug> --kind floor_plan|site_plan [--type a|b]

Yapılanlar: dosyayı photos-src/<slug>.png olarak kopyalar, locales/photos.json'a
kayıpsız ("lossless") bir kayıt ve villas.json → plans.items'a bir giriş ekler.
Sonra: python3 scripts/optimize-images.py && python3 scripts/build-locales.py
Alan tablosu (plans.rooms) plandan okunarak elle doldurulur.
"""
import argparse, json, os, re, shutil
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALT = {("floor_plan", "a"): "plan_type_a", ("floor_plan", "b"): "plan_type_b",
       ("floor_plan", None): "plan_floors", ("site_plan", None): "plan_site"}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source"); ap.add_argument("slug")
    ap.add_argument("--kind", required=True, choices=["floor_plan", "site_plan"])
    ap.add_argument("--type", choices=["a", "b"])
    a = ap.parse_args()
    if not re.fullmatch(r"plan-[a-z0-9-]+", a.slug):
        raise SystemExit("slug 'plan-' ile başlamalı, ör. plan-type-a")
    im = Image.open(a.source); im.load()
    dest = os.path.join(ROOT, "photos-src", a.slug + ".png")
    im.convert("RGB").save(dest, optimize=True) if im.mode not in ("RGB", "L") else shutil.copyfile(a.source, dest)
    mpath = os.path.join(ROOT, "locales/photos.json")
    manifest = json.load(open(mpath, encoding="utf-8"))
    manifest["photos"] = [p for p in manifest["photos"] if p["slug"] != a.slug] + [{
        "slug": a.slug, "src": a.slug + ".png", "original": os.path.basename(a.source), "room": "plan",
        "alt": ALT[(a.kind, a.type if a.kind == "floor_plan" else None)], "lossless": True,
        "width": im.width, "height": im.height}]
    with open(mpath, "w", encoding="utf-8") as f:
        f.write(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n")
    vpath = os.path.join(ROOT, "locales/villas.json")
    villas = json.load(open(vpath, encoding="utf-8"))
    items = [i for i in villas["plans"]["items"] if i["slug"] != a.slug]
    items.append({"slug": a.slug, "kind": a.kind, "type": a.type})
    villas["plans"]["items"] = items
    with open(vpath, "w", encoding="utf-8") as f:
        f.write(json.dumps(villas, ensure_ascii=False, indent=2) + "\n")
    print(f"{a.slug}: {im.width}×{im.height} eklendi. Şimdi optimize-images.py ve build-locales.py çalıştırın.")

if __name__ == "__main__":
    main()
