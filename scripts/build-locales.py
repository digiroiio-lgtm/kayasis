"""Build static locale pages from the Turkish source and translation catalogues.
Run python3 scripts/build-locales.py after changing the template or catalogues.
Planned locales require a complete translation catalogue before publishing.
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
config = json.loads((root / "locales/config.json").read_text())
source = (root / "locales/template.html").read_text()
for locale in config["locales"]:
    if locale["status"] != "published":
        continue
    code = locale["code"]
    html = source
    if code != "tr":
        catalogue = json.loads((root / f"locales/{code}.json").read_text())
        for original, translated in sorted(catalogue.items(), key=lambda item: -len(item[0])):
            html = html.replace(original, translated)
        html = html.replace('<html lang="tr">', f'<html lang="{code}">')
    html = html.replace(f'href="/{code}/" lang=', f'aria-current="page" href="/{code}/" lang=')
    directory = root / code
    directory.mkdir(exist_ok=True)
    (directory / "index.html").write_text(html)
    if code == config["defaultLocale"]:
        (root / "index.html").write_text(html)
