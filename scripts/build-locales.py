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

# Sales data shared by every language. Unknown figures stay null and are
# shown as "on request"; nothing is invented on the page.
DATA = json.loads((ROOT / "locales/villas.json").read_text())
STATUSES = {"available", "reserved", "sold", "on_request"}
STAGES = {"planning", "groundwork", "structure", "finishing", "complete"}
TYPE_ROWS = [
    ("bedrooms", "bedrooms", "count"),
    ("bathrooms", "bathrooms", "count"),
    ("net_interior_area", "net_interior_m2", "m2"),
    ("floors", "floors", "count"),
    ("plot_area", "plot_m2", "m2"),
    ("private_pool", "private_pool", "bool"),
]
if set(DATA["types"]) != {"a", "b"}:
    raise ValueError("villas.json must describe types a and b.")
if [v["no"] for v in DATA["villas"]] != list(range(1, 11)):
    raise ValueError("villas.json must list villas 1 to 10 in order.")
for villa in DATA["villas"]:
    if villa["status"] not in STATUSES or villa["type"] not in {"a", "b", None}:
        raise ValueError(f"Invalid status or type for villa {villa['no']}.")
if DATA["delivery"]["construction_stage"] not in STAGES | {None}:
    raise ValueError("Invalid construction_stage in villas.json.")
handover = DATA["delivery"]["handover"]
if handover is not None and not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", handover):
    raise ValueError("handover must look like 2027-06.")
LOCALE_LABELS = {item["code"]: item["label"] for item in LOCALES}
for code in DATA["sales"]["languages"]:
    if code not in LOCALE_LABELS:
        raise ValueError(f"Unknown sales language code: {code}")

def euros(value, code):
    return f"{number(value, code)} €" if code in {"fr", "pl"} else f"€{number(value, code)}"

def escape(text):
    return html.escape(str(text), quote=True)

def value_html(value, kind, msg, code):
    if value is None:
        return f'<span class="pending">{escape(msg["on_request"])}</span>'
    if kind == "bool":
        return escape(msg["yes"] if value else msg["no"])
    if kind == "m2":
        return escape(f"{number(value, code)} m²")
    if kind == "eur":
        return escape(euros(value, code))
    if kind == "included":
        return escape(msg["included"] if value else msg["not_included"])
    return escape(number(value, code))

def type_comparison(msg, code):
    rows = "".join(
        f'<tr><th scope="row">{escape(msg[label])}</th>'
        + "".join(f"<td>{value_html(DATA['types'][t][key], kind, msg, code)}</td>" for t in "ab")
        + "</tr>"
        for label, key, kind in TYPE_ROWS
    )
    return (
        f'<table class="compare"><thead><tr><th scope="col">{escape(msg["feature"])}</th>'
        f'<th scope="col">{escape(msg["type_a"])}</th><th scope="col">{escape(msg["type_b"])}</th>'
        f"</tr></thead><tbody>{rows}</tbody></table>"
    )

def villa_list(msg, code):
    villas = DATA["villas"]
    # A column appears only once the sales team has supplied at least one value.
    columns = [
        (label, key, kind)
        for label, key, kind in [("type_col", "type", "type"), ("plot_col", "plot_m2", "m2"), ("price_col", "price_eur", "eur")]
        if any(v[key] is not None for v in villas)
    ]
    items = []
    for villa in villas:
        cells = []
        for label, key, kind in columns:
            value = villa[key]
            shown = escape(msg["type_" + value]) if kind == "type" and value else value_html(value, kind, msg, code)
            cells.append(f'<span><small>{escape(msg[label])}</small>{shown}</span>')
        status = villa["status"]
        attrs = f'data-villa="{villa["type"] or "undecided"}" data-villa-no="{villa["no"]}" data-topic="pricing"'
        if status == "sold":
            items.append(
                f'<li class="sold"><div><span class="villa-no">{escape(msg["villa"])} {villa["no"]:02d}</span>'
                + "".join(cells)
                + f'<span class="status status-sold">{escape(msg["status_sold"])}</span></div></li>'
            )
            continue
        items.append(
            f'<li><a href="#iletisim" {attrs}><span class="villa-no">{escape(msg["villa"])} {villa["no"]:02d}</span>'
            + "".join(cells)
            + f'<span class="status status-{status.replace("_", "-")}">{escape(msg["status_" + status])}</span>'
            + f'<span class="go">{escape(msg["enquire"])}</span></a></li>'
        )
    return '<ol class="villa-list">' + "".join(items) + "</ol>"

def row(label, value):
    return f"<div><dt>{escape(label)}</dt><dd>{value}</dd></div>"

def delivery(msg, code):
    stage = DATA["delivery"]["construction_stage"]
    stage_html = escape(msg["stage_" + stage]) if stage else value_html(None, "", msg, code)
    hand = DATA["delivery"]["handover"]
    hand_html = escape(hand[5:] + ("/" if code in {"en", "fr"} else ".") + hand[:4]) if hand else value_html(None, "", msg, code)
    rows = [row(msg["construction_stage"], stage_html), row(msg["expected_handover"], hand_html)]
    rows += [
        row(msg[key], value_html(value, "included", msg, code))
        for key, value in DATA["delivery"]["included"].items()
    ]
    return (
        f'<dl>{"".join(rows[:2])}</dl><p class="eyebrow included-title">{escape(msg["included_in_sale"])}</p>'
        f'<dl>{"".join(rows[2:])}</dl>'
    )

CATEGORIES = ["transport", "education", "health", "shopping", "leisure"]
for item in DATA["location"]["destinations"]:
    if item["category"] not in CATEGORIES:
        raise ValueError(f"Unknown category for {item['place']}")
    if item["measured_from"] not in {"project", "school", None}:
        raise ValueError(f"measured_from must be project, school or null: {item['place']}")

def number(value, code):
    whole, _, decimals = f"{value:,}".partition(".")
    separator = {"en": ","}.get(code, "\u00a0" if code in {"fr", "pl"} else ".")
    point = "." if code == "en" else ","
    return whole.replace(",", separator) + (point + decimals if decimals else "")

ICON_PATHS = {
    "transport": '<path d="M2 16l20-6-20-6 3 6-3 6z"/><path d="M5 10h9"/>',
    "education": '<path d="M2 9l10-5 10 5-10 5-10-5z"/><path d="M6 11v5c3 2 9 2 12 0v-5"/><path d="M22 9v6"/>',
    "health": '<path d="M12 20s-8-4.8-8-10.5A4.5 4.5 0 0 1 12 7a4.5 4.5 0 0 1 8 2.5C20 15.2 12 20 12 20z"/><path d="M7 12h3l1.5-2.5 2 5 1.5-2.5h2"/>',
    "shopping": '<path d="M5 8h14l-1 12H6L5 8z"/><path d="M9 8V6a3 3 0 0 1 6 0v2"/>',
    "leisure": '<path d="M12 21v-6"/><path d="M12 15c-4 0-6-3-6-6a6 6 0 0 1 12 0c0 3-2 6-6 6z"/><path d="M3 21h18"/>',
}

def icon(category):
    return (
        '<svg aria-hidden="true" class="cat-icon" viewBox="0 0 24 24" width="26" height="26" fill="none" '
        'stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">'
        + ICON_PATHS[category] + "</svg>"
    )

def location_guide(msg, code):
    """Five categories of nearby places. Distances appear only once they have
    been measured from the villas themselves (measured_from == "project")."""
    blocks = []
    any_measured = False
    for category in CATEGORIES:
        rows = []
        for item in DATA["location"]["destinations"]:
            if item["category"] != category:
                continue
            distance = ""
            if item["measured_from"] == "project" and item.get("km") is not None:
                any_measured = True
                distance = f'<span class="far">{escape(number(item["km"], code))}&nbsp;km'
                if item.get("minutes"):
                    distance += f'<small>{escape(msg["drive_minutes"].replace("{n}", str(item["minutes"])))}</small>'
                distance += "</span>"
            rows.append(
                f'<li><span><strong>{escape(msg["place_" + item["place"]])}</strong>'
                f'<small>{escape(msg["why_" + item["place"]])}</small></span>{distance}</li>'
            )
        blocks.append(f'<div class="place-group">{icon(category)}<h3>{escape(msg["cat_" + category])}</h3><ul>{"".join(rows)}</ul></div>')
    note = msg["loc_measured_note"] if any_measured else msg["loc_pending_note"]
    return f'<div class="place-grid">{"".join(blocks)}</div><p class="note">{escape(note)}</p>'

def sales_contact(msg, code):
    sales = DATA["sales"]
    lines = []
    if sales["agency"]:
        lines.append(row(msg["sales_agency"], escape(sales["agency"])))
    if sales["contact_name"]:
        lines.append(row(msg["contact_person"], escape(sales["contact_name"])))
    if sales["phone"]:
        tel = re.sub(r"[^\d+]", "", sales["phone"])
        lines.append(row(msg["phone"], f'<a href="tel:{tel}">{escape(sales["phone"])}</a>'))
    if sales["whatsapp"]:
        digits = re.sub(r"\D", "", sales["whatsapp"])
        lines.append(row("WhatsApp", f'<a href="https://wa.me/{digits}">{escape(sales["whatsapp"])}</a>'))
    if sales["languages"]:
        lines.append(row(msg["spoken_languages"], escape(", ".join(LOCALE_LABELS[c] for c in sales["languages"]))))
    if not lines:
        return ""
    return f'<div class="sales-contact"><p class="eyebrow">{escape(msg["your_contact"])}</p><dl>{"".join(lines)}</dl></div>'

WHY_CARDS = [
    # (key, own photo or None, icon for cards without a Kayasis photo)
    ("peace", "yerlesim", None),
    ("edu", None, "education"),
    ("health", None, "health"),
    ("coast", None, "coast"),
    ("growth", "panorama", None),
]
ICON_PATHS["coast"] = '<path d="M2 15c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2"/><path d="M2 19c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2"/><circle cx="16" cy="7" r="3"/>'

def why_cards(msg):
    """Location advantages. Only Kayasis's own photography is used; other
    cards show an icon until licensed photos are supplied."""
    cards = []
    for key, photo, icon_name in WHY_CARDS:
        if photo:
            visual = (
                f'<img alt="" decoding="async" loading="lazy" height="1200" width="1600" '
                f'sizes="(max-width:700px) 90vw, 30vw" src="/images/{photo}-640.webp" '
                f'srcset="/images/{photo}-640.webp 640w, /images/{photo}-1600.webp 1600w"/>'
            )
        else:
            visual = f'<div class="why-icon">{icon(icon_name).replace("26", "54")}</div>'
        cards.append(
            f'<article class="why-card">{visual}<h3>{escape(msg["why_" + key + "_t"])}</h3>'
            f'<p>{escape(msg["why_" + key])}</p></article>'
        )
    return f'<div class="why-location"><h3 class="why-title">{escape(msg["why_heading"])}</h3><div class="why-grid">{"".join(cards)}</div></div>'

NEIGHBOURHOOD = DATA.get("neighborhood_gallery", {}).get("photos", [])
for shot in NEIGHBOURHOOD:
    if not re.fullmatch(r"[a-z0-9-]+", shot["photo"]):
        raise ValueError(f"Invalid photo name: {shot['photo']}")
    for size in (640, 1600):
        if not (ROOT / f"images/{shot['photo']}-{size}.webp").exists():
            raise ValueError(f"Missing images/{shot['photo']}-{size}.webp")

def neighbourhood_gallery(msg):
    """Shown only once at least three licensed photos are listed."""
    if len(NEIGHBOURHOOD) < 3:
        return ""
    figures = []
    for shot in NEIGHBOURHOOD:
        name = escape(msg["place_" + shot["place"]])
        credit = f'<small>{escape(shot["credit"])}</small>' if shot.get("credit") else ""
        figures.append(
            f'<figure><img alt="{name}" decoding="async" loading="lazy" height="1200" width="1600" '
            f'sizes="(max-width:700px) 82vw, 40vw" src="/images/{shot["photo"]}-1600.webp" '
            f'srcset="/images/{shot["photo"]}-640.webp 640w, /images/{shot["photo"]}-1600.webp 1600w"/>'
            f'<figcaption>{name}<span>{escape(msg["why_" + shot["place"]])}</span>{credit}</figcaption></figure>'
        )
    return (
        f'<section id="cevre"><p class="eyebrow">{escape(msg["nbg_eyebrow"])}</p><h2>{escape(msg["nbg_heading"])}</h2>'
        f'<p class="nbg-intro">{escape(msg["nbg_intro"])}</p><div class="nbg-strip">{"".join(figures)}</div></section>'
    )

def nbg_menu(msg):
    return f'<a href="#cevre">{escape(msg["nbg_eyebrow"])}</a>' if len(NEIGHBOURHOOD) >= 3 else ""

def whatsapp_cta(msg):
    number = DATA["sales"]["whatsapp"]
    if not number:
        return ""
    digits = re.sub(r"\D", "", number)
    return f'<a class="cta ghost" href="https://wa.me/{digits}">{escape(msg["whatsapp_cta"])}</a>'

def faq_schema(msg):
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": msg[f"faq_q{i}"],
             "acceptedAnswer": {"@type": "Answer", "text": msg[f"faq_a{i}"]}}
            for i in range(1, 9)
        ],
    }
    body = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{body}</script>'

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
    page = page.replace("@@TYPE_COMPARISON@@", type_comparison(messages, code))
    page = page.replace("@@VILLA_LIST@@", villa_list(messages, code))
    page = page.replace("@@DELIVERY@@", delivery(messages, code))
    page = page.replace("@@LOCATION_GUIDE@@", location_guide(messages, code))
    page = page.replace("@@WHATSAPP_CTA@@", whatsapp_cta(messages))
    page = page.replace("@@WHY_CARDS@@", why_cards(messages))
    page = page.replace("@@NEIGHBOURHOOD_GALLERY@@", neighbourhood_gallery(messages))
    page = page.replace("@@NBG_MENU@@", nbg_menu(messages))
    page = page.replace("@@SALES_CONTACT@@", sales_contact(messages, code))
    page = page.replace("@@VILLA_OPTIONS@@", "".join(
        f'<option value="{n}">{escape(messages["villa"])} {n:02d}</option>' for n in range(1, 11)
    ))
    page = page.replace("@@LANG@@", code)
    page = page.replace("@@LANGUAGE_MENU@@", language_menu)
    page = page.replace("@@SEO@@", "\n".join(links + [faq_schema(messages)]))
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
