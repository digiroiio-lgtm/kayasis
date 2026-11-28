"""Build the six static landing pages, SEO links and sitemap.

Run python3 scripts/build-locales.py from the repository.
The public origin is configured in locales/config.json.
"""
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "locales/config.json").read_text())
ORIGIN = CONFIG["origin"].rstrip("/")
if urlparse(ORIGIN).scheme != "https" or not urlparse(ORIGIN).netloc:
    raise ValueError("Configure an absolute HTTPS origin.")
LOCALES = CONFIG["locales"]
DEFAULT = CONFIG["defaultLocale"]
if len({locale["code"] for locale in LOCALES}) != len(LOCALES):
    raise ValueError("Locale codes must be unique.")
if DEFAULT not in {locale["code"] for locale in LOCALES}:
    raise ValueError("Default locale must have a catalogue.")
SOURCE = (ROOT / "locales/template.html").read_text()
REFERENCE = json.loads((ROOT / "locales/en.json").read_text())
TOKEN = re.compile(r"\{\{([a-z0-9_]+)\}\}")

def page_path(code):
    return "/" if code == DEFAULT else f"/{code}/"

def absolute(code):
    return ORIGIN + page_path(code)

catalogues = {}
for locale in LOCALES:
    code = locale["code"]
    messages = json.loads((ROOT / f"locales/{code}.json").read_text())
    if messages.keys() != REFERENCE.keys() or any(
        not isinstance(value, str) or not value.strip() for value in messages.values()
    ):
        raise ValueError(f"Incomplete or mismatched catalogue: {code}")
    catalogues[code] = messages

for locale in LOCALES:
    code = locale["code"]
    messages = catalogues[code]
    page = TOKEN.sub(lambda match: html.escape(messages[match[1]], quote=True), SOURCE)
    links = [f'<link rel="canonical" href="{absolute(code)}">']
    links += [
        f'<link rel="alternate" hreflang="{item["code"]}" href="{absolute(item["code"])}">'
        for item in LOCALES
    ]
    links.append(f'<link rel="alternate" hreflang="x-default" href="{absolute(DEFAULT)}">')
    language_links = "".join(
        f'<a href="{page_path(item["code"])}" lang="{item["code"]}" '
        f'hreflang="{item["code"]}"'
        + (' aria-current="page"' if item["code"] == code else '')
        + f'>{html.escape(item["label"])}</a>'
        for item in LOCALES
    )
    language_menu = (
        '<details class="language-picker"><summary>'
        + code.upper()
        + '</summary><nav aria-label="'
        + html.escape(messages["languages"], quote=True)
        + '">' + language_links + '</nav></details>'
    )
    page = page.replace("@@LANG@@", code)
    page = page.replace("@@LANGUAGE_MENU@@", language_menu)
    page = page.replace("@@SEO@@", "\n".join(links))
    page = page.replace(
        "@@PAGE_COPY@@",
        json.dumps(messages, ensure_ascii=False).replace("<", "\\u003c"),
    )
    if "@@" in page or TOKEN.search(page):
        raise ValueError(f"Unresolved template marker: {code}")
    target = ROOT / page_path(code).strip("/") if code != DEFAULT else ROOT
    target.mkdir(exist_ok=True)
    (target / "index.html").write_text(page, encoding="utf-8")

# The legacy Turkish address is served by a permanent redirect in Vercel.
legacy = ROOT / DEFAULT / "index.html"
if legacy.exists():
    legacy.unlink()
    if not any(legacy.parent.iterdir()):
        legacy.parent.rmdir()

SITEMAP = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML = "http://www.w3.org/1999/xhtml"
ET.register_namespace("", SITEMAP)
ET.register_namespace("xhtml", XHTML)
urlset = ET.Element(f"{{{SITEMAP}}}urlset")
for locale in LOCALES:
    item = ET.SubElement(urlset, f"{{{SITEMAP}}}url")
    ET.SubElement(item, f"{{{SITEMAP}}}loc").text = absolute(locale["code"])
    for alternate in LOCALES + [{"code": "x-default"}]:
        alt_code = alternate["code"]
        ET.SubElement(item, f"{{{XHTML}}}link", {
            "rel": "alternate",
            "hreflang": alt_code,
            "href": absolute(DEFAULT if alt_code == "x-default" else alt_code),
        })
ET.indent(urlset)
(ROOT / "sitemap.xml").write_bytes(ET.tostring(urlset, encoding="utf-8", xml_declaration=True))
(ROOT / "robots.txt").write_text(
    f"User-agent: *\nAllow: /\nDisallow: /locales/\nDisallow: /scripts/\n\nSitemap: {ORIGIN}/sitemap.xml\n"
)
print(f"Built {len(LOCALES)} localized landing pages.")
