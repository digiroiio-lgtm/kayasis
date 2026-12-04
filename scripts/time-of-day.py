#!/usr/bin/env python3
"""Galeri boşluğu fotoğrafından (gallery-05) günün saatlerine göre ışık versiyonları üretir.

Çıktı: photos-src/tod-07.png, tod-16.png, tod-20.png, tod-22.png (öğle = gallery-05'in kendisi).
Sonra: python3 scripts/optimize-images.py && python3 scripts/build-locales.py
Bu bir görselleştirmedir; sitede 'Görselleştirme' etiketiyle gösterilir.
Pencere ve ışık konumları gallery-05'e göre elle ölçülmüştür (1024 px genişliğe göre).
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_photos = {p['slug']: p for p in json.load(open(os.path.join(ROOT, 'locales/photos.json'), encoding='utf-8'))['photos']}
src = Image.open(os.path.join(ROOT, 'photos-src', _photos['gallery-05']['src'])).convert('RGB')
W, H = src.size; k = W / 1024
def poly(pts): return [(x*k, y*k) for x, y in pts]
win = Image.new('L', (W, H), 0); d = ImageDraw.Draw(win)
d.polygon(poly([(120,72),(430,160),(430,390),(120,415)]), 255)
d.polygon(poly([(125,505),(430,450),(430,575),(220,683),(125,683)]), 255)
frost = Image.new('L', (W, H), 0); ImageDraw.Draw(frost).polygon(poly([(550,180),(700,148),(700,408),(550,395)]), 255)
win = np.asarray(win.filter(ImageFilter.GaussianBlur(2*k)), dtype=np.float32)[..., None] / 255
frost = np.asarray(frost.filter(ImageFilter.GaussianBlur(2*k)), dtype=np.float32)[..., None] / 255
img = np.asarray(src, dtype=np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
def glow(cx, cy, r, s=1.0):
    return s * np.exp(-(((xx - cx*k)**2 + (yy - cy*k)**2) / (2 * (r*k)**2)))[..., None]
def line_glow(x0, y0, x1, y1, r, s=1.0):
    g = np.zeros((H, W, 1), np.float32)
    for t in np.linspace(0, 1, 24): g = np.maximum(g, glow(x0 + (x1-x0)*t, y0 + (y1-y0)*t, r, s))
    return g
lamps = (glow(915, 262, 30, .9) + glow(915, 300, 70, .35) + glow(998, 222, 22, .7) + glow(998, 260, 50, .25)
         + line_glow(700, 0, 760, 80, 6, .8) + line_glow(880, 0, 912, 185, 6, .9) + line_glow(880, 0, 912, 185, 40, .18) + glow(930, 420, 170, .18) + glow(560, 560, 380, .10))
warm = np.array([1.0, .72, .42], np.float32)
def grade(gain, tint, contrast=1.0, sky=None, sky_gain=1.0, lamp=0.0, frost_glow=0.0):
    x = img * gain * np.array(tint, np.float32)
    x = (x - .5) * contrast + .5
    if sky is not None:
        s = img * np.array(sky, np.float32) * sky_gain
        x = x * (1 - win) + s * win
    l = np.clip(lamps * warm * lamp + frost * warm * frost_glow * 0.35, 0, 1)
    x = 1 - (1 - np.clip(x, 0, 1)) * (1 - l)
    return np.clip(x, 0, 1)
variants = {
 '07': grade(.88, (1.03, .97, 1.0), .92, sky=(1.08, .86, .86), sky_gain=1.0),
 '16': grade(1.0, (1.08, .98, .84), 1.05, sky=(1.12, .9, .66), sky_gain=1.0, lamp=0),
 '20': grade(.38, (.78, .82, 1.05), 1.0, sky=(.55, .5, .95), sky_gain=.55, lamp=.7, frost_glow=.2),
 '22': grade(.16, (.75, .8, 1.1), 1.0, sky=(.12, .16, .4), sky_gain=.35, lamp=1.0, frost_glow=.3),
}
for n, a in variants.items():
    Image.fromarray((a * 255).astype(np.uint8)).save(os.path.join(ROOT, 'photos-src', f'tod-{n}.png'), optimize=True)
    print(f'photos-src/tod-{n}.png')
