"""Build the localized landing pages, location guides, SEO links and sitemap.

Run python3 scripts/build-locales.py from the repository.
The public origin is configured in locales/config.json.
"""
import html
import json
import os
import shutil
from urllib.parse import quote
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
STATUSES = {"available", "reserved", "sold", "on_request", "lived_in"}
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
    return f"{number(value, code)} €" if code in {"fr", "pl", "ru", "sv", "no", "fi"} else f"€{number(value, code)}"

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

def residents_section(msg, code):
    """'Life has begun at Kayasis': lived-in villas, optional consented resident quotes."""
    lived = [v["no"] for v in DATA["villas"] if v["status"] == "lived_in"]
    if not lived:
        return ""
    quotes = "".join(
        f'<blockquote><p>“{escape(q["text"][code])}”</p><cite>{escape(msg["life_resident"].format(n=f"{q['villa']:02d}"))}</cite></blockquote>'
        for q in DATA["residents"]["quotes"])
    return (f'<section class="spread life" id="yasam"><div><p class="eyebrow">{escape(msg["life_eyebrow"])}</p>'
            f'<h2>{escape(msg["life_heading"])}</h2></div><div><p class="life-stat"><strong>{len(lived)}</strong>'
            f'<span>{escape(msg["life_stat"])}</span></p><p>{escape(msg["life_text"])}</p>{quotes}'
            f'<a class="life-cta" data-topic="viewing" href="#iletisim">{escape(msg["visit_cta"])}</a></div></section>')

def villa_list(msg, code):
    villas = DATA["villas"]
    # A column appears only once the sales team has supplied at least one value.
    columns = [
        (label, key, kind)
        for label, key, kind in [("type_col", "type", "type"), ("plot_col", "plot_m2", "m2"), ("price_col", "price_eur", "eur")]
        if any(v[key] is not None for v in villas) or (key == "price_eur" and DATA["sales"].get("price_on_request"))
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
        if status in {"sold", "lived_in"}:  # not for sale: no enquiry link; lived-in villas drop the price cell
            shown_cells = [cell for col, cell in zip(columns, cells) if not (status == "lived_in" and col[1] == "price_eur")]
            items.append(
                f'<li class="{status.replace("_", "-")}"><div><span class="villa-no">{escape(msg["villa"])} {villa["no"]:02d}</span>'
                + "".join(shown_cells)
                + f'<span class="status status-{status.replace("_", "-")}">{escape(msg["status_" + status])}</span></div></li>'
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
    separator = {"en": ","}.get(code, "\u00a0" if code in {"fr", "pl", "ru", "sv", "no", "fi"} else ".")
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
    # (key, own photo slug from locales/photos.json or None, icon for cards without a Kayasis photo)
    ("peace", "aerial-03", None),
    ("edu", "loc-education", None),
    ("health", "loc-health", None),
    ("coast", "loc-coast", None),
    ("growth", "aerial-12", None),
]
ICON_PATHS["coast"] = '<path d="M2 15c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2"/><path d="M2 19c2.5 0 2.5-2 5-2s2.5 2 5 2 2.5-2 5-2 2.5 2 5 2"/><circle cx="16" cy="7" r="3"/>'

def why_cards(msg, code):
    """Location advantages: Kayasis drone photos plus three Unsplash-licensed
    stock photos (credits in locales/guide/facts.json → image_credits)."""
    cards = []
    for key, photo, icon_name in WHY_CARDS:
        if photo:
            visual = picture(photo, code, "(max-width:700px) 45vw, 18vw", zoom=False)
        else:
            visual = f'<div class="why-icon">{icon(icon_name).replace("26", "54")}</div>'
        cards.append(
            f'<article class="why-card">{visual}<h3>{escape(msg["why_" + key + "_t"])}</h3>'
            f'<p>{escape(msg["why_" + key])}</p></article>'
        )
    return f'<div class="why-location"><h3 class="why-title">{escape(msg["why_heading"])}</h3><div class="why-grid">{"".join(cards)}</div></div>'

NEIGHBOURHOOD = DATA.get("neighborhood_gallery", {}).get("photos", [])

def neighbourhood_gallery(msg, code):
    """Aerial strip around the villas (Kayasis' own drone photos). Shown with 3+ photos."""
    if len(NEIGHBOURHOOD) < 3:
        return ""
    figures = []
    for shot in NEIGHBOURHOOD:
        caption = ""
        if shot.get("place"):
            credit = f'<small>{escape(shot["credit"])}</small>' if shot.get("credit") else ""
            caption = f'<figcaption>{escape(msg["place_" + shot["place"]])}<span>{escape(msg["why_" + shot["place"]])}</span>{credit}</figcaption>'
        figures.append(f'<figure>{picture(shot["photo"], code, "(max-width:700px) 82vw, 40vw")}{caption}</figure>')
    return (
        f'<section id="cevre"><p class="eyebrow">{escape(msg["nbg_eyebrow"])}</p><h2>{escape(msg["nbg_heading"])}</h2>'
        f'<p class="nbg-intro">{escape(msg["nbg_intro"])}</p><div class="nbg-strip">{"".join(figures)}</div></section>'
    )

# ---------------------------------------------------------------------------
# Interactive lifestyle map (#harita): Mapbox GL JS, loaded when the section
# nears the viewport (map.js). Data in locales/map.json, copy in
# locales/map/<code>.json (falls back to English while a translation is missing).
# ---------------------------------------------------------------------------
MAP = json.loads((ROOT / "locales/map.json").read_text())
MAP_COPY = {}
for _item in LOCALES:
    _f = ROOT / f"locales/map/{_item['code']}.json"
    MAP_COPY[_item["code"]] = json.loads(_f.read_text()) if _f.exists() else None
MAP_MSG_KEYS = {"toplum": "toplum_koleji", "bilim": "bilim_university", "migros": "migros_dosemealti"}

def lifestyle_map(msg, code):
    token = CONFIG.get("mapbox_token") or os.environ.get("MAPBOX_TOKEN")
    if not token:
        return ""
    c = MAP_COPY[code] or MAP_COPY["en"]
    places = []
    for p in MAP["places"]:
        key = MAP_MSG_KEYS.get(p["id"], p["id"])
        name = c["names"].get(p["id"]) or msg.get("place_" + key)
        text = c["texts"].get(p["id"]) or msg.get("why_" + key, "")
        q = name if p["id"] not in c["names"] else name.split(" and ")[0]
        places.append({**{k: p[k] for k in ("id", "cat", "group", "views", "ll", "line_km", "road_km", "min")},
                       "name": name, "text": text,
                       "km_txt": number(p["line_km"], code), "road_txt": number(p["road_km"], code)})
    data = {"token": token, "lang": code, "area": MAP["area"], "views": MAP["views"], "places": places,
            "copy": {k: v for k, v in c.items() if k not in ("names", "texts")}}
    groups = "".join(f'<button type="button" data-group="{g}" aria-pressed="false">{escape(c["group_" + g])}</button>' for g in MAP["groups"])
    t = MAP["turkey"]
    inset = (f'<svg class="lmap-inset" viewBox="-6 -6 {t["w"] + 12} {t["h"] + 12}" role="img" aria-label="{escape(c["inset_label"])}">'
             f'<path d="{t["d"]}"/><circle cx="{t["antalya"][0]}" cy="{t["antalya"][1]}" r="5"/>'
             f'<text x="{t["antalya"][0] + 9}" y="{t["antalya"][1] + 4}">Antalya</text></svg>')
    return (f'<div class="lmap" id="harita"><div class="lmap-head"><div><p class="eyebrow">{escape(c["eyebrow"])}</p>'
            f'<h3>{escape(c["heading"])}</h3></div><p>{escape(c["intro"])}</p></div>'
            f'<div class="lmap-bar"><div class="lmap-views" role="group"><button type="button" data-view="antalya" aria-pressed="true">{escape(c["view_antalya"])}</button>'
            f'<button type="button" data-view="near" aria-pressed="false">{escape(c["view_near"])}</button></div>'
            f'<div class="lmap-groups" role="group"><button type="button" data-group="" aria-pressed="true">{escape(c["all"])}</button>{groups}</div></div>'
            f'<div class="lmap-stage"><div class="lmap-canvas" id="lmap-canvas"><p class="lmap-loading">{escape(c["loading"])}</p></div>{inset}'
            f'<div class="lmap-card" id="lmap-card" hidden></div></div>'
            f'<p class="note">{escape(c["note"])}</p>'
            '<script id="lmap-data" type="application/json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + '</script></div>')

STRAIGHT_LINE = DATA["location"]["straight_line"]
MAP_PHOTOS = ("map-01", "map-02", "map-03", "map-04")

def straight_line_panel(msg, code):
    """Straight-line distances measured from the villas, next to the distance maps."""
    if STRAIGHT_LINE["measured_from"] != "project":
        return ""
    rows = "".join(
        f'<li><span>{escape(msg[item["label"]])}</span><strong>{escape(number(item["km"], code))}&nbsp;km</strong></li>'
        for item in STRAIGHT_LINE["items"])
    img = picture(MAP_PHOTOS[0], code, "(max-width:700px) 92vw, 60vw").replace("<img ", '<img data-set="maps" ', 1)
    return (f'<div class="crow" aria-labelledby="h-crow"><div><p class="eyebrow">{escape(msg["sl_eyebrow"])}</p>'
            f'<h3 id="h-crow">{escape(msg["sl_heading"])}</h3><ul class="crow-list">{rows}</ul>'
            f'<p class="note">{escape(msg["sl_note"])}</p></div><figure>{img}</figure></div>')

def nbg_menu(msg):
    return f'<a href="#cevre">{escape(msg["nbg_eyebrow"])}</a>' if len(NEIGHBOURHOOD) >= 3 else ""

def whatsapp_cta(msg):
    number = DATA["sales"]["whatsapp"]
    if not number:
        return ""
    digits = re.sub(r"\D", "", number)
    return f'<a class="cta ghost" href="https://wa.me/{digits}">{escape(msg["whatsapp_cta"])}</a>'

def faq_schema(msg, extra=None):
    data = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": msg[f"faq_q{i}"],
             "acceptedAnswer": {"@type": "Answer", "text": msg[f"faq_a{i}"]}}
            for i in range(1, 9)
        ] + ([{"@type": "Question", "name": extra[0], "acceptedAnswer": {"@type": "Answer", "text": extra[1]}}] if extra else []),
    }
    body = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{body}</script>'

# ---------------------------------------------------------------------------
# Location guide: one page per language with the full, categorised FAQ.
# Content lives in locales/guide/<code>.json; answers never carry distances,
# which are only published once measured from the villas.
# ---------------------------------------------------------------------------
GUIDE_LINKS = {"konum", "villa-tipleri", "villalar", "galeri", "bolge", "iletisim"}
SLUGS = {item["code"]: item["guideSlug"] for item in LOCALES}
STYLE = re.search(r"<style>(.*?)</style>", SOURCE, re.S)[1].replace("@@FOOTER_CSS@@", "")
GUIDE_CSS = (
    ".guide-head{display:flex;align-items:center;justify-content:space-between;gap:25px;width:88%;margin:auto;padding:28px 0;border-bottom:1px solid var(--line)}"
    ".guide-head .brand{text-decoration:none;font-size:32px;line-height:1;letter-spacing:.3em}"
    ".guide{width:min(980px,88%);margin:60px auto 0}.crumbs{font-size:11px;letter-spacing:.04em;margin-bottom:40px}.crumbs a{color:#62695e}"
    ".guide h1{font-size:clamp(2.6rem,5.5vw,5rem);margin:10px 0 26px}.guide .lead{font-size:17px;max-width:62ch;color:#4b5348}"
    ".toc{display:flex;flex-wrap:wrap;gap:10px;margin:34px 0 70px}.toc a{border:1px solid var(--line);padding:9px 16px;font-size:12px;text-decoration:none}.toc a:hover{background:var(--sand)}"
    ".guide section{margin-bottom:70px}.guide section>h2{font-size:clamp(1.9rem,3.2vw,2.8rem);margin:0 0 8px}.guide section>p{color:#62695e;margin-bottom:22px}"
    ".qa{border-bottom:1px solid var(--line)}.qa:first-of-type{border-top:1px solid var(--line)}.qa summary{list-style:none;cursor:pointer;padding:20px 34px 20px 0;position:relative}"
    ".qa summary::-webkit-details-marker{display:none}.qa summary:after{content:\"+\";position:absolute;right:4px;top:20px;font:22px var(--sans)}.qa[open] summary:after{content:\"\\2013\"}"
    ".qa h3{font-size:20px;line-height:1.35;letter-spacing:-.01em;margin:0}.qa p{margin:0 0 14px;max-width:66ch;color:#4b5348}.qa .more{display:inline-block;margin-bottom:22px;font-size:12px}"
    ".guide .plan-visit{margin:30px 0 80px}.guide footer{width:100%}"
    "@media(max-width:700px){.guide-head .brand{font-size:22px;letter-spacing:.2em}.guide{margin-top:35px}.qa h3{font-size:17px}.guide .plan-visit{padding:28px}}"
)

def guide_path(code):
    return page_path(code) + SLUGS[code] + "/"

FLAG_SVG = {
    "tr": '<rect width="30" height="20" fill="#E30A17"/><circle cx="11" cy="10" r="5" fill="#fff"/><circle cx="12.25" cy="10" r="4" fill="#E30A17"/><polygon points="14.80,10.00 16.49,9.41 16.53,7.62 17.61,9.05 19.32,8.53 18.30,10.00 19.32,11.47 17.61,10.95 16.53,12.38 16.49,10.59" fill="#fff"/>',
    "en": '<clipPath id="ID"><path d="M15,10h15v10zv10h-15zh-15v-10zv-10h15z"/></clipPath><rect width="30" height="20" fill="#012169"/><path d="M0,0L30,20M30,0L0,20" stroke="#fff" stroke-width="4"/><path d="M0,0L30,20M30,0L0,20" clip-path="url(#ID)" stroke="#C8102E" stroke-width="2"/><path d="M15,0v20M0,10h30" stroke="#fff" stroke-width="6"/><path d="M15,0v20M0,10h30" stroke="#C8102E" stroke-width="3.6"/>',
    "de": '<rect width="30" height="20" fill="#FFCE00"/><rect width="30" height="13.34" fill="#DD0000"/><rect width="30" height="6.67" fill="#000"/>',
    "fr": '<rect width="30" height="20" fill="#ED2939"/><rect width="20" height="20" fill="#fff"/><rect width="10" height="20" fill="#002654"/>',
    "pl": '<rect width="30" height="20" fill="#DC143C"/><rect width="30" height="10" fill="#fff"/>',
    "nl": '<rect width="30" height="20" fill="#21468B"/><rect width="30" height="13.34" fill="#fff"/><rect width="30" height="6.67" fill="#AE1C28"/>',
    "ru": '<rect width="30" height="20" fill="#D52B1E"/><rect width="30" height="13.34" fill="#0039A6"/><rect width="30" height="6.67" fill="#fff"/>',
    "sv": '<rect width="30" height="20" fill="#006AA7"/><rect x="9.375" width="3.75" height="20" fill="#FECC02"/><rect y="8" width="30" height="4" fill="#FECC02"/>',
    "no": '<rect width="30" height="20" fill="#BA0C2F"/><rect x="8.18" width="5.45" height="20" fill="#fff"/><rect y="7.5" width="30" height="5" fill="#fff"/><rect x="9.55" width="2.73" height="20" fill="#00205B"/><rect y="8.75" width="30" height="2.5" fill="#00205B"/>',
    "fi": '<rect width="30" height="20" fill="#fff"/><rect x="8.33" width="5" height="20" fill="#002F6C"/><rect y="7.27" width="30" height="5.45" fill="#002F6C"/>',
}
_flag_ids = iter(range(1, 10**6))

def flag(code):
    """Small decorative flag; ids are unique so repeated flags never clash."""
    body = FLAG_SVG[code].replace("ID", f"flag-clip-{next(_flag_ids)}")
    return f'<svg aria-hidden="true" class="flag" viewBox="0 0 30 20" width="21" height="14" focusable="false">{body}</svg>'

OG_LOCALES = {"tr": "tr_TR", "en": "en_GB", "de": "de_DE", "fr": "fr_FR", "pl": "pl_PL", "nl": "nl_NL", "ru": "ru_RU", "sv": "sv_SE", "no": "nb_NO", "fi": "fi_FI"}

def social_tags(code, title, description, url):
    """Share preview (WhatsApp, Facebook, LinkedIn, X) and site icons for every page."""
    image = ORIGIN + "/images/og-kayasis.jpg"
    tags = [
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">',
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">',
        '<meta name="theme-color" content="#30382f">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Kayasis Villas">',
        f'<meta property="og:title" content="{escape(title)}">',
        f'<meta property="og:description" content="{escape(description)}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{image}">',
        '<meta property="og:image:width" content="1200">',
        '<meta property="og:image:height" content="630">',
        '<meta property="og:image:type" content="image/jpeg">',
        f'<meta property="og:locale" content="{OG_LOCALES[code]}">',
    ]
    tags += [f'<meta property="og:locale:alternate" content="{OG_LOCALES[c]}">' for c in OG_LOCALES if c != code]
    tags += ['<meta name="twitter:card" content="summary_large_image">', f'<meta name="twitter:image" content="{image}">']
    return tags

def sub_language_menu(code, msg, path_of):
    links = "".join(
        f'<a href="{path_of(item["code"])}" lang="{item["code"]}" hreflang="{item["code"]}"'
        + (' aria-current="page"' if item["code"] == code else "")
        + f'>{flag(item["code"])}<span>{html.escape(item["label"])}</span></a>'
        for item in LOCALES
    )
    return (
        f'<details class="language-picker"><summary aria-label="{escape(msg["languages"])}: {code.upper()}">'
        f'{flag(code)}<span>{code.upper()}</span></summary>'
        f'<nav aria-label="{escape(msg["languages"])}">{links}</nav></details>'
    )

def guide_language_menu(code, msg):
    return sub_language_menu(code, msg, guide_path)

PARTNER_SLUGS = {item["code"]: item["partnerSlug"] for item in LOCALES}

def partner_path(code):
    return page_path(code) + PARTNER_SLUGS[code] + "/"

FOOTER_CSS = (
    ".site-footer{display:block;width:88%;margin:auto;border-top:1px solid var(--line);padding:50px 0 34px;font-size:12px}"
    ".site-footer .cols{display:grid;grid-template-columns:1fr 1fr 1.4fr;gap:40px}.site-footer .f-head{font:10px var(--sans);letter-spacing:.2em;text-transform:uppercase;margin:0 0 16px}"
    ".site-footer ul{list-style:none;margin:0;padding:0}.site-footer li{margin:0 0 9px}.site-footer a{text-decoration:none}.site-footer a:hover{text-decoration:underline}"
    ".site-footer .b2b{background:var(--sand);padding:24px}.site-footer .b2b p{color:#4b5348;margin:0 0 14px;max-width:44ch}.site-footer .b2b .b2b-cta{font-weight:600}"
    ".site-footer .b2b-models{margin:0 0 16px}.site-footer .b2b-models li{margin:0 0 6px}.site-footer .b2b-models a::before{content:'→ ';color:#8c7250}.site-footer .b2b .b2b-direct{margin:12px 0 0;font-size:11px}"
    ".site-footer .base{display:flex;justify-content:space-between;gap:20px;margin-top:40px;padding-top:20px;border-top:1px solid var(--line);color:#62695e;font-size:11px}"
    "@media(max-width:700px){.site-footer .cols{grid-template-columns:1fr;gap:28px}}"
)

SALES_EMAIL = "sales@kayasisvillas.com"

def partner_direct(code):
    p = partners[code]
    links = []
    number = DATA["sales"]["whatsapp"]
    if number:
        digits = re.sub(r"\D", "", number)
        links.append(f'<a href="https://wa.me/{digits}?text={quote(p["wa_text"])}">WhatsApp</a>')
    links.append(f'<a href="mailto:{SALES_EMAIL}?subject={quote("Kayasis Villas | " + p["mail_subject"])}">{escape(p["contact_email"])}</a>')
    return " · ".join(links)

def footer(code, fmsg, on_home):
    home = "" if on_home else page_path(code)
    link = lambda anchor, label: f'<li><a href="{home}#{anchor}">{escape(label)}</a></li>'
    return (
        '<footer class="site-footer"><div class="cols">'
        f'<nav aria-label="{escape(fmsg["col_project"])}"><p class="f-head">{escape(fmsg["col_project"])}</p><ul>'
        + link("mimari", fmsg["architecture"]) + link("villa-tipleri", fmsg["villa_types"])
        + link("villalar", fmsg["villas"]) + link("galeri", fmsg["gallery"]) + "</ul></nav>"
        f'<nav aria-label="{escape(fmsg["col_info"])}"><p class="f-head">{escape(fmsg["col_info"])}</p><ul>'
        f'<li><a href="{guide_path(code)}">{escape(fmsg["location_guide"])}</a></li>'
        + f'<li><a href="{buying_path(code)}">{escape(BUYING[code]["footer_link"])}</a></li>'
        + link("sss", fmsg["faq"]) + link("iletisim", fmsg["contact"])
        + f'<li><a href="https://www.kadarchitect.com/portfolio/kayasis-villas/">{escape(fmsg["architect"])}</a></li></ul></nav>'
        f'<div class="b2b"><p class="f-head">{escape(fmsg["col_b2b"])}</p><p>{escape(fmsg["b2b_text"])}</p>'
        + '<ul class="b2b-models">' + "".join(
            f'<li><a href="{partner_path(code)}#{m["id"]}">{escape(m["title"])}</a></li>' for m in partners[code]["models"]) + '</ul>'
        f'<a class="b2b-cta" href="{partner_path(code)}#apply">{escape(fmsg["b2b_link"])}</a>'
        f'<p class="b2b-direct">{partner_direct(code)}</p></div>'
        '</div><div class="base"><span>© 2026 Kayasis Villas</span>'
        + (f'<a href="{privacy_path(code)}">{escape(PRIVACY[code]["footer_link"])}</a>' if PRIVACY_ON else "")
        +         f'<a href="#top">{escape(fmsg["back_to_top"])}</a></div></footer>'
    )

def build_guide(code, msg, guide):
    home = page_path(code)
    sections = []
    faq_entities = []
    for category in guide["categories"]:
        items = []
        for item in category["items"]:
            more = ""
            if item.get("link"):
                if item["link"] not in GUIDE_LINKS:
                    raise ValueError(f"Unknown guide link {item['link']} ({code})")
                more = f'<a class="more" href="{home}#{item["link"]}">{escape(guide["link_labels"][item["link"]])} →</a>'
            items.append(
                f'<details class="qa"><summary><h3>{escape(item["q"])}</h3></summary>'
                f'<p>{escape(item["a"])}</p>{more}</details>'
            )
            faq_entities.append({"@type": "Question", "name": item["q"],
                                 "acceptedAnswer": {"@type": "Answer", "text": item["a"]}})
        sections.append(
            f'<section id="{category["id"]}" aria-labelledby="h-{category["id"]}">'
            f'<h2 id="h-{category["id"]}">{escape(category["title"])}</h2><p>{escape(category["intro"])}</p>'
            + "".join(items) + "</section>"
        )
    toc = "".join(f'<a href="#{c["id"]}">{escape(c["title"])}</a>' for c in guide["categories"])
    url = ORIGIN + guide_path(code)
    schema = [
        {"@context": "https://schema.org", "@type": "WebPage", "name": guide["h1"], "url": url,
         "inLanguage": code, "description": guide["meta_description"],
         "about": {"@type": "Place", "name": "Döşemealtı, Antalya",
                   "address": {"@type": "PostalAddress", "addressLocality": "Döşemealtı",
                               "addressRegion": "Antalya", "addressCountry": "TR"}}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": guide["breadcrumb_home"], "item": absolute(code)},
            {"@type": "ListItem", "position": 2, "name": guide["breadcrumb_guide"], "item": url}]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq_entities},
    ]
    head_links = [f'<link rel="canonical" href="{url}">']
    head_links += [f'<link rel="alternate" hreflang="{i["code"]}" href="{ORIGIN + guide_path(i["code"])}">' for i in LOCALES]
    head_links.append(f'<link rel="alternate" hreflang="x-default" href="{ORIGIN + guide_path(DEFAULT)}">')
    head_links += social_tags(code, guide["page_title"], guide["meta_description"], url)
    ld = "".join(
        '<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
        for x in schema
    )
    return (
        f'<!DOCTYPE html>\n<html lang="{code}">\n<head>\n<meta charset="utf-8"/>\n'
        '<meta content="width=device-width,initial-scale=1" name="viewport"/>\n'
        f'<meta content="{escape(guide["meta_description"])}" name="description"/>\n'
        f'<title>{escape(guide["page_title"])}</title>\n<style>{STYLE}{GUIDE_CSS}{FOOTER_CSS}</style>\n'
        + "\n".join(head_links) + "\n" + ld + "\n</head>\n<body id=\"top\">\n"
        f'<header class="guide-head"><a class="brand" href="{home}">KAYASIS</a>'
        f'<div class="language-switch">{guide_language_menu(code, msg)}</div></header>\n'
        f'<main class="guide"><nav aria-label="Breadcrumb" class="crumbs"><a href="{home}">{escape(guide["breadcrumb_home"])}</a> / '
        f'<span aria-current="page">{escape(guide["breadcrumb_guide"])}</span></nav>'
        f'<p class="eyebrow">{escape(guide["updated"])}</p><h1>{escape(guide["h1"])}</h1>'
        f'<p class="lead">{escape(guide["intro"])}</p><p class="note">{escape(guide["distance_note"])}</p>'
        f'<nav aria-label="{escape(guide["on_this_page"])}" class="toc">{toc}</nav>'
        + "".join(sections)
        + f'<div class="plan-visit"><div><h3>{escape(guide["cta_heading"])}</h3><p>{escape(guide["cta_text"])}</p></div>'
        f'<div class="visit-actions"><a class="cta visit" href="{home}?topic=viewing#iletisim">{escape(guide["cta_button"])}</a>'
        f'{whatsapp_cta(msg)}</div></div></main>\n'
        + footer(code, partners[code]["footer"], False) + "\n</body>\n</html>\n"
    )

GUIDE_REFERENCE = json.loads((ROOT / "locales/guide/en.json").read_text())
def check_guide(code, guide):
    if guide.keys() != GUIDE_REFERENCE.keys() or guide["link_labels"].keys() != GUIDE_REFERENCE["link_labels"].keys():
        raise ValueError(f"Guide keys differ: {code}")
    shape = lambda g: [(c["id"], [i.get("link") for i in c["items"]]) for c in g["categories"]]
    if shape(guide) != shape(GUIDE_REFERENCE):
        raise ValueError(f"Guide structure differs from English: {code}")
    texts = [guide[k] for k in guide if isinstance(guide[k], str)]
    texts += [t for c in guide["categories"] for t in [c["title"], c["intro"]] + [x for i in c["items"] for x in (i["q"], i["a"])]]
    if any(not t.strip() for t in texts):
        raise ValueError(f"Empty guide text: {code}")

_svg = lambda body: f'<svg class="model-icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
MODEL_ICONS = {
    "listing": _svg('<path d="M3 21h18M5 21V9l7-5 7 5v12M9 21v-6h6v6"/>'),
    "referral": _svg('<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6M15 14.5c3 0 6 2 6 5.5"/>'),
    "cobroker": _svg('<path d="M2 12l4-4 4 2 3-2 3 1 4-1 2 4-6 6-3-1-3 2-3-2-3 1z"/><path d="M10 10l3 3M12 15l2 2"/>'),
    "viewing": _svg('<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4M9 15l2 2 4-4"/>'),
}

def build_partner(code, msg, p):
    home = page_path(code)
    url = ORIGIN + partner_path(code)
    blocks = "".join(
        f'<article><span class="num">0{i}</span><h3>{escape(b["title"])}</h3><p>{escape(b["text"])}</p></article>'
        for i, b in enumerate(p["blocks"], 1)
    )
    models = "".join(
        f'<article class="model" id="{m["id"]}">{MODEL_ICONS[m["interest"]]}<div><h3>{escape(m["title"])}</h3><p>{escape(m["text"])}</p>'
        f'<a class="model-cta" data-interest="{m["interest"]}" href="#apply">{escape(m["cta"])} →</a></div></article>'
        for m in p["models"]
    )
    opt = lambda value, key: f'<option value="{value}">{escape(p[key])}</option>'
    form = (
        f'<form action="https://formspree.io/f/xaeozjwp" class="partner-form" id="partner-form" method="POST">'
        '<input name="form" type="hidden" value="Partner application"/>'
        f'<input name="language" type="hidden" value="{code}"/>'
        '<input aria-hidden="true" class="gotcha" name="_gotcha" tabindex="-1" autocomplete="off"/>'
        f'<label>{escape(p["f_company"])}<input name="company" required maxlength="120" autocomplete="organization"/></label>'
        f'<label>{escape(p["f_country"])}<input name="country" required maxlength="80" autocomplete="country-name"/></label>'
        f'<label>{escape(p["f_website"])}<input name="website" required maxlength="200" type="url" placeholder="https://"/></label>'
        f'<label>{escape(p["f_contact"])}<input name="contact" required maxlength="100" autocomplete="name"/></label>'
        f'<label>{escape(p["f_email"])}<input name="email" required maxlength="254" type="email" autocomplete="email"/></label>'
        f'<label>{escape(p["f_markets"])}<input name="markets" required maxlength="160" placeholder="{escape(p["f_markets_hint"])}"/></label>'
        f'<label>{escape(p["f_focus"])}<select name="focus">{opt("villas","o_focus_villas")}{opt("residences","o_focus_residences")}{opt("investment","o_focus_investment")}</select></label>'
        f'<label>{escape(p["f_experience"])}<select name="experience">{opt("none","o_exp_none")}{opt("short","o_exp_short")}{opt("long","o_exp_long")}</select></label>'
        f'<label class="wide">{escape(p["f_interest"])}<select name="interest">{opt("cobroker","o_int_cobroker")}{opt("listing","o_int_listing")}{opt("referral","o_int_referral")}{opt("buyer","o_int_buyer")}{opt("viewing","o_int_viewing")}<option value="specs">{escape(INTERIOR[code]["topic_specs"])}</option>{opt("info","o_int_info")}</select></label>'
        f'<label class="wide">{escape(p["f_message"])}<textarea name="message" rows="4" maxlength="1200"></textarea></label>'
        f'<div class="wide"><button class="cta" type="submit">{escape(msg["partner_submit"])}</button><p class="note">{escape(msg["email_help"])}</p>'
        f'<p class="form-privacy">{escape(msg["form_privacy"])}{privacy_link(code)}</p><p aria-live="polite" class="form-status" role="status"></p></div>'
        '</form>'
        f'<p class="partner-fallback">{escape(p["f_noscript"])} <a href="mailto:sales@kayasisvillas.com">sales@kayasisvillas.com</a></p>'
    )
    copy = {k: p[k] for k in p if k.startswith(("f_", "o_")) or k == "mail_subject"}
    copy.update({k: msg[k] for k in ("form_sending", "form_success", "form_error")})
    schema = [
        {"@context": "https://schema.org", "@type": "WebPage", "name": p["h1"], "url": url,
         "inLanguage": code, "description": p["meta_description"]},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": p["breadcrumb_home"], "item": absolute(code)},
            {"@type": "ListItem", "position": 2, "name": p["breadcrumb_page"], "item": url}]},
    ]
    head_links = [f'<link rel="canonical" href="{url}">']
    head_links += [f'<link rel="alternate" hreflang="{i["code"]}" href="{ORIGIN + partner_path(i["code"])}">' for i in LOCALES]
    head_links.append(f'<link rel="alternate" hreflang="x-default" href="{ORIGIN + partner_path(DEFAULT)}">')
    head_links += social_tags(code, p["page_title"], p["meta_description"], url)
    ld = "".join(
        '<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
        for x in schema
    )
    return (
        f'<!DOCTYPE html>\n<html lang="{code}">\n<head>\n<meta charset="utf-8"/>\n'
        '<meta content="width=device-width,initial-scale=1" name="viewport"/>\n'
        f'<meta content="{escape(p["meta_description"])}" name="description"/>\n'
        f'<title>{escape(p["page_title"])}</title>\n<style>{STYLE}{GUIDE_CSS}{FOOTER_CSS}{PARTNER_CSS}</style>\n'
        + "\n".join(head_links) + "\n" + ld + '\n</head>\n<body id="top">\n'
        f'<header class="guide-head"><a class="brand" href="{home}">KAYASIS</a>'
        f'<div class="language-switch">{sub_language_menu(code, msg, partner_path)}</div></header>\n'
        f'<main class="guide partner"><nav aria-label="Breadcrumb" class="crumbs"><a href="{home}">{escape(p["breadcrumb_home"])}</a> / '
        f'<span aria-current="page">{escape(p["breadcrumb_page"])}</span></nav>'
        f'<p class="eyebrow">{escape(p["eyebrow"])}</p><h1>{escape(p["h1"])}</h1><p class="loc-sub">{escape(p["subtitle"])}</p>'
        f'<p class="lead">{escape(p["intro"])}</p>'
        f'<div class="partner-actions"><a class="cta visit" data-interest="cobroker" href="#apply">{escape(p["cta_partner"])}</a>'
        f'<a class="cta ghost" data-interest="buyer" href="#apply">{escape(p["cta_buyer"])}</a></div>'
        f'<section class="models" aria-labelledby="models-h"><p class="eyebrow">{escape(p["models_eyebrow"])}</p><h2 id="models-h">{escape(p["models_heading"])}</h2>'
        f'<p>{escape(p["models_intro"])}</p><div class="model-grid">{models}</div>'
        f'<p class="model-direct">{escape(p["contact_direct"])} {partner_direct(code)} · <a href="mailto:{SALES_EMAIL}">{SALES_EMAIL}</a></p></section>'
        f'<section aria-labelledby="offer"><h2 id="offer">{escape(p["blocks_heading"])}</h2><div class="offer-grid">{blocks}</div></section>'
        f'<section class="apply" id="apply" aria-labelledby="apply-h"><h2 id="apply-h">{escape(p["form_heading"])}</h2><p>{escape(p["form_intro"])}</p>{form}</section>'
        '</main>\n'
        + footer(code, p["footer"], False)
        + '\n<script id="partner-copy" type="application/json">' + json.dumps(copy, ensure_ascii=False).replace("<", "\\u003c") + "</script>"
        '<script defer src="/forms.js"></script><script defer src="/partners.js"></script>\n</body>\n</html>\n'
    )

PARTNER_CSS = (
    ".models{margin-bottom:80px}.model-grid{display:grid;grid-template-columns:1fr 1fr;gap:1px;background:var(--line);border:1px solid var(--line);margin-top:28px}"
    ".model{display:flex;gap:18px;background:var(--paper);padding:28px;scroll-margin-top:30px}.model:target{background:var(--sand)}.model-icon{flex:none;width:44px;height:44px;padding:10px;background:var(--sand);color:var(--ink)}"
    ".model h3{font-size:1.45rem;margin:4px 0 12px}.model p{font-size:14px;margin:0 0 14px}.model-cta{font-size:12px;font-weight:600;letter-spacing:.04em;text-decoration:none}.model-cta:hover{text-decoration:underline}"
    ".model-direct{font-size:13px;margin-top:22px}.model:target .model-icon{background:var(--paper)}"
    "@media(max-width:700px){.model-grid{grid-template-columns:1fr}.model{padding:22px}.model-cta{display:inline-block;padding:8px 0}}"
    ".partner .loc-sub{margin:-8px 0 18px}.partner-actions{display:flex;flex-wrap:wrap;gap:12px;margin:30px 0 80px}.partner .cta.visit{background:var(--ink);color:var(--paper);border-color:var(--ink)}"
    ".offer-grid{display:grid;grid-template-columns:1fr 1fr;gap:0 40px}.offer-grid article{border-top:1px solid var(--line);padding:22px 0 26px}.offer-grid .num{font-size:10px;letter-spacing:.2em;color:#8c7250}"
    ".offer-grid h3{font-size:22px;margin:8px 0 10px}.offer-grid p{color:#4b5348;margin:0}"
    ".apply{background:#303d34;color:#f2efe8;padding:50px;margin-top:20px}.apply>p{color:#d2d6ce}"
    ".partner-form:not([hidden]){display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:28px}.partner-form label{display:grid;gap:8px;font-size:10px;letter-spacing:.04em}"
    ".partner-form input,.partner-form select,.partner-form textarea{min-width:0;width:100%;padding:10px 0;border:0;border-bottom:1px solid #829084;border-radius:0;background:transparent;color:#f2efe8;font-size:13px}"
    ".gotcha{position:absolute;left:-9999px;width:1px;height:1px;opacity:0}.partner-form .form-privacy{font-size:10px;color:#d2d6ce}.partner-form .form-status:not(:empty){margin-top:14px;padding:12px 14px;border:1px solid #829084;font-size:12px}.partner-form .form-status a{color:inherit}.partner-form select option{background:#303d34}.partner-form .note{color:#d2d6ce;margin-top:14px}.partner-form button{width:100%}.apply .partner-fallback{font-size:12px;margin-top:24px}"
    "@media(max-width:700px){.offer-grid,.partner-form:not([hidden]){grid-template-columns:1fr}.apply{padding:28px}}"
)

PARTNER_REFERENCE = json.loads((ROOT / "locales/partners/en.json").read_text())
partners = {}
for locale in LOCALES:
    code = locale["code"]
    data = json.loads((ROOT / f"locales/partners/{code}.json").read_text())
    if (data.keys() != PARTNER_REFERENCE.keys() or data["footer"].keys() != PARTNER_REFERENCE["footer"].keys()
            or len(data["blocks"]) != len(PARTNER_REFERENCE["blocks"])
            or [m["id"] for m in data["models"]] != [m["id"] for m in PARTNER_REFERENCE["models"]]):
        raise ValueError(f"Partner content differs from English: {code}")
    partners[code] = data

# ---------------------------------------------------------------------------
# Buyer's guide: buying property in Antalya as a foreigner, one page per
# language. Content lives in locales/buying/<code>.json.
# ---------------------------------------------------------------------------
BUYING = {item["code"]: json.loads((ROOT / f"locales/buying/{item['code']}.json").read_text()) for item in LOCALES}
BUYING_REFERENCE = BUYING["en"]
for _code, _b in BUYING.items():
    _shape = lambda x: [(s["id"], tuple(sorted(s)), len(s.get("list", [])), len(s.get("paragraphs", []))) for s in x["sections"]]
    if _b.keys() != BUYING_REFERENCE.keys() or _shape(_b) != _shape(BUYING_REFERENCE) or len(_b["faq"]) != len(BUYING_REFERENCE["faq"]):
        raise ValueError(f"Buyer's guide differs from English: {_code}")
    if not re.fullmatch(r"[a-z0-9-]+", _b["slug"]):
        raise ValueError(f"Invalid buyer's guide slug: {_code}")

def buying_path(code):
    return page_path(code) + BUYING[code]["slug"] + "/"

BUYING_CSS = (
    ".buying .notice{border-left:3px solid #8c7250;background:#e8e1d3;padding:16px 20px;font-size:13px;color:#4b5348;margin:0 0 10px}"
    ".buying section>p{color:#4b5348;max-width:68ch;margin-bottom:16px}.buying section>h2{margin-bottom:18px}"
    ".buying ol,.buying ul.points{margin:0;padding:0;list-style:none;max-width:72ch}.buying li{position:relative;padding:12px 0 12px 44px;border-bottom:1px solid var(--line);color:#4b5348}"
    ".buying ol{counter-reset:step}.buying ol li:before{counter-increment:step;content:counter(step,decimal-leading-zero);position:absolute;left:0;top:13px;font:15px Georgia,serif;color:#8c7250}"
    ".buying ul.points li:before{content:\"\";position:absolute;left:6px;top:24px;width:14px;height:1px;background:#8c7250}"
)

# ---------------------------------------------------------------------------
# Privacy notice: locales/privacy/<code>.json + settings.json. Hidden until
# settings.published is true: then the page, footer link, form links and
# sitemap entries appear. Until then it is rendered only into .preview/.
# ---------------------------------------------------------------------------
PRIVACY_SETTINGS = json.loads((ROOT / "locales/privacy/settings.json").read_text())
PRIVACY = {item["code"]: json.loads((ROOT / f"locales/privacy/{item['code']}.json").read_text()) for item in LOCALES}
PRIVACY_ON = PRIVACY_SETTINGS["published"] is True
for _code, _p in PRIVACY.items():
    _ref = PRIVACY["en"]
    _shape = lambda x: [(s["id"] if x is _ref else None, len(s.get("paragraphs", [])), len(s.get("list", [])), len(s.get("after", [])),
                         len((s.get("table") or {}).get("rows", []))) for s in x["sections"]]
    if (_p.keys() - {"_translation_pending"} != _ref.keys() or [(a[1:]) for a in _shape(_p)] != [(a[1:]) for a in _shape(_ref)]
            or not re.fullmatch(r"[a-z0-9-]+", _p["slug"])):
        raise ValueError(f"Privacy notice differs from English: {_code}")
    _texts = lambda x: [y for v in (x.values() if isinstance(x, dict) else x) for y in (_texts(v) if isinstance(v, (dict, list)) else [v])]
    if PRIVACY_ON and (_p.get("_translation_pending") or any("[" in str(t) for t in _texts(_p)) or not PRIVACY_SETTINGS["updated"]):
        raise ValueError(f"Privacy notice is not ready to publish ({_code}): translation, [placeholders] or settings.updated.")

def privacy_path(code):
    return page_path(code) + PRIVACY[code]["slug"] + "/"

def privacy_link(code):
    """Link after the short form notice; empty while the notice is unpublished."""
    return f' <a href="{privacy_path(code)}">{escape(PRIVACY[code]["form_link"])}</a>' if PRIVACY_ON else ""

PRIVACY_CSS = (
    ".privacy section{margin-bottom:56px}.privacy section>p{color:#4b5348;max-width:68ch;margin-bottom:16px}"
    ".privacy table{width:100%;max-width:900px;border-collapse:collapse;font-size:13px;margin:8px 0 18px}"
    ".privacy th,.privacy td{text-align:left;vertical-align:top;padding:10px 14px 10px 0;border-bottom:1px solid var(--line);font-weight:400;color:#4b5348}"
    ".privacy thead th{font-size:10px;letter-spacing:.16em;text-transform:uppercase;color:#62695e}"
    ".privacy ul{margin:0 0 16px;padding-left:20px;max-width:68ch;color:#4b5348}.privacy li{margin-bottom:6px}.privacy .updated{font-size:12px;color:#62695e}"
    "@media(max-width:700px){.privacy table{display:block;overflow-x:auto}}"
)

def build_privacy(code, msg, data):
    home = page_path(code)
    url = ORIGIN + privacy_path(code)
    sections = []
    for sec in data["sections"]:
        body = "".join(f"<p>{escape(p)}</p>" for p in sec.get("paragraphs", []))
        if sec.get("list"):
            body += "<ul>" + "".join(f"<li>{escape(i)}</li>" for i in sec["list"]) + "</ul>"
        if sec.get("table"):
            t = sec["table"]
            body += ("<table><thead><tr>" + "".join(f'<th scope="col">{escape(h)}</th>' for h in t["head"]) + "</tr></thead><tbody>"
                     + "".join("<tr>" + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for r in t["rows"]) + "</tbody></table>")
        body += "".join(f"<p>{escape(p)}</p>" for p in sec.get("after", []))
        sections.append(f'<section id="{sec["id"]}" aria-labelledby="h-{sec["id"]}"><h2 id="h-{sec["id"]}">{escape(sec["h2"])}</h2>{body}</section>')
    updated = PRIVACY_SETTINGS["updated"]
    head_links = [f'<link rel="canonical" href="{url}">']
    head_links += [f'<link rel="alternate" hreflang="{i["code"]}" href="{ORIGIN + privacy_path(i["code"])}">' for i in LOCALES]
    head_links.append(f'<link rel="alternate" hreflang="x-default" href="{ORIGIN + privacy_path("en")}">')
    robots = "" if PRIVACY_ON else '<meta content="noindex,nofollow" name="robots"/>\n'
    return (
        f'<!DOCTYPE html>\n<html lang="{code}">\n<head>\n<meta charset="utf-8"/>\n'
        '<meta content="width=device-width,initial-scale=1" name="viewport"/>\n' + robots +
        f'<meta content="{escape(data["meta_description"])}" name="description"/>\n'
        f'<title>{escape(data["page_title"])}</title>\n<style>{STYLE}{GUIDE_CSS}{FOOTER_CSS}{PRIVACY_CSS}</style>\n'
        + "\n".join(head_links) + '\n</head>\n<body id="top">\n'
        f'<header class="guide-head"><a class="brand" href="{home}">KAYASIS</a>'
        f'<div class="language-switch">{sub_language_menu(code, msg, privacy_path)}</div></header>\n'
        f'<main class="guide privacy"><nav aria-label="Breadcrumb" class="crumbs"><a href="{home}">{escape(data["breadcrumb_home"])}</a> / '
        f'<span aria-current="page">{escape(data["breadcrumb_page"])}</span></nav>'
        f'<p class="eyebrow">{escape(data["eyebrow"])}</p><h1>{escape(data["h1"])}</h1>'
        f'<p class="lead">{escape(data["intro"])}</p>' + "".join(sections)
        + (f'<p class="updated">{escape(data["updated_label"])}: {escape(updated)}</p>' if updated else "")
        + "</main>\n" + footer(code, partners[code]["footer"], False) + "\n</body>\n</html>\n"
    )

def build_buying(code, msg, data):
    home = page_path(code)
    url = ORIGIN + buying_path(code)
    sections = []
    for sec in data["sections"]:
        body = "".join(f"<p>{escape(p)}</p>" for p in sec.get("paragraphs", []))
        if sec.get("list"):
            tag = "ol" if sec.get("ordered") else 'ul class="points"'
            close = "ol" if sec.get("ordered") else "ul"
            body += f"<{tag}>" + "".join(f"<li>{escape(i)}</li>" for i in sec["list"]) + f"</{close}>"
        sections.append(f'<section id="{sec["id"]}" aria-labelledby="h-{sec["id"]}"><h2 id="h-{sec["id"]}">{escape(sec["h2"])}</h2>{body}</section>')
    faq = "".join(
        f'<details class="qa"><summary><h3>{escape(f["q"])}</h3></summary><p>{escape(f["a"])}</p></details>'
        for f in data["faq"]
    )
    toc = "".join(f'<a href="#{s["id"]}">{escape(s["h2"])}</a>' for s in data["sections"])
    steps = next(s for s in data["sections"] if s["id"] == "steps")
    schema = [
        {"@context": "https://schema.org", "@type": "WebPage", "name": data["h1"], "url": url, "inLanguage": code,
         "description": data["meta_description"], "dateModified": "2026-11-28"},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": data["breadcrumb_home"], "item": absolute(code)},
            {"@type": "ListItem", "position": 2, "name": data["breadcrumb_page"], "item": url}]},
        {"@context": "https://schema.org", "@type": "HowTo", "name": steps["h2"],
         "step": [{"@type": "HowToStep", "position": i, "text": t} for i, t in enumerate(steps["list"], 1)]},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in data["faq"]]},
    ]
    head_links = [f'<link rel="canonical" href="{url}">']
    head_links += [f'<link rel="alternate" hreflang="{i["code"]}" href="{ORIGIN + buying_path(i["code"])}">' for i in LOCALES]
    head_links.append(f'<link rel="alternate" hreflang="x-default" href="{ORIGIN + buying_path("en")}">')
    head_links += social_tags(code, data["page_title"], data["meta_description"], url)
    ld = "".join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False).replace("<", "\\u003c") + "</script>" for x in schema)
    return (
        f'<!DOCTYPE html>\n<html lang="{code}">\n<head>\n<meta charset="utf-8"/>\n'
        '<meta content="width=device-width,initial-scale=1" name="viewport"/>\n'
        f'<meta content="{escape(data["meta_description"])}" name="description"/>\n'
        f'<title>{escape(data["page_title"])}</title>\n<style>{STYLE}{GUIDE_CSS}{FOOTER_CSS}{BUYING_CSS}</style>\n'
        + "\n".join(head_links) + "\n" + ld + '\n</head>\n<body id="top">\n'
        f'<header class="guide-head"><a class="brand" href="{home}">KAYASIS</a>'
        f'<div class="language-switch">{sub_language_menu(code, msg, buying_path)}</div></header>\n'
        f'<main class="guide buying"><nav aria-label="Breadcrumb" class="crumbs"><a href="{home}">{escape(data["breadcrumb_home"])}</a> / '
        f'<span aria-current="page">{escape(data["breadcrumb_page"])}</span></nav>'
        f'<p class="eyebrow">{escape(data["eyebrow"])}</p><h1>{escape(data["h1"])}</h1>'
        f'<p class="lead">{escape(data["intro"])}</p><p class="notice" role="note">{escape(data["disclaimer"])}</p>'
        f'<nav aria-label="{escape(data["on_this_page"])}" class="toc">{toc}</nav>'
        + "".join(sections)
        + f'<section id="faq" aria-labelledby="h-faq"><h2 id="h-faq">{escape(data["faq_heading"])}</h2>{faq}</section>'
        f'<div class="plan-visit"><div><h3>{escape(data["cta_heading"])}</h3><p>{escape(data["cta_text"])}</p></div>'
        f'<div class="visit-actions"><a class="cta visit" href="{home}?topic=viewing#iletisim">{escape(data["cta_button"])}</a>'
        f'{whatsapp_cta(msg)}</div></div></main>\n'
        + footer(code, partners[code]["footer"], False) + "\n</body>\n</html>\n"
    )

# ---------------------------------------------------------------------------
# Inside the villas: floor-by-floor features shared by all ten villas.
# Content lives in locales/interior/<code>.json.
# ---------------------------------------------------------------------------
INTERIOR = {item["code"]: json.loads((ROOT / f"locales/interior/{item['code']}.json").read_text()) for item in LOCALES}
for _code, _i in INTERIOR.items():
    _ref = INTERIOR["en"]
    if (_i.keys() != _ref.keys() or [c["id"] for c in _i["cards"]] != [c["id"] for c in _ref["cards"]]
            or any(len(x["points"]) != len(y["points"]) for x, y in zip(_i["cards"], _ref["cards"]))
            or _i["gallery_categories"].keys() != _ref["gallery_categories"].keys()
            or len(_i["independent_points"]) != len(_ref["independent_points"])
            or [r["id"] for r in _i["rooms"]] != [r["id"] for r in _ref["rooms"]]
            or [r["id"] for r in _i["details"]] != [r["id"] for r in _ref["details"]]):
        raise ValueError(f"Interior content differs from English: {_code}")
# ---------------------------------------------------------------------------
# Project photos: locales/photos.json (manifest) + locales/photos/<code>.json
# (alt text). WebP files come from scripts/optimize-images.py.
# ---------------------------------------------------------------------------
PHOTOS = {p["slug"]: p for p in json.loads((ROOT / "locales/photos.json").read_text())["photos"] if not p.get("source_only")}
PHOTO_ALT = {item["code"]: json.loads((ROOT / f"locales/photos/{item['code']}.json").read_text())["alt"] for item in LOCALES}
for _code, _alts in PHOTO_ALT.items():
    if _alts.keys() != PHOTO_ALT["en"].keys() or any(not v.strip() for v in _alts.values()):
        raise ValueError(f"Photo alt text differs from English: {_code}")
for _p in PHOTOS.values():
    if _p["alt"] not in PHOTO_ALT["en"]:
        raise ValueError(f"Missing alt text key for photo {_p['slug']}: {_p['alt']}")
    for _suffix in ("640", "1024", "full"):
        if not (ROOT / f"images/{_p['slug']}-{_suffix}.webp").exists():
            raise ValueError(f"Run scripts/optimize-images.py: images/{_p['slug']}-{_suffix}.webp is missing")

def photo_srcset(slug):
    p = PHOTOS[slug]
    widths = [w for w in (640, 1024) if w < p["width"]]
    parts = [f"/images/{slug}-{w}.webp {w}w" for w in widths] + [f"/images/{slug}-full.webp {p['width']}w"]
    return ", ".join(parts)

def picture(slug, code, sizes, lazy=True, cls="", zoom=True, alt=None):
    """Responsive <img> for a manifest photo. zoom=True makes it open in the viewer."""
    p = PHOTOS[slug]
    text = PHOTO_ALT[code][p["alt"]] if alt is None else alt
    attrs = [f'alt="{escape(text)}"', 'decoding="async"', f'height="{p["height"]}"', f'width="{p["width"]}"',
             f'sizes="{sizes}"', f'src="/images/{slug}-1024.webp"', f'srcset="{photo_srcset(slug)}"']
    attrs.append('loading="lazy"' if lazy else 'fetchpriority="high"')
    if cls:
        attrs.append(f'class="{cls}"')
    if zoom:
        attrs.append(f'data-zoom="/images/{slug}-full.webp"')
    return f'<img {" ".join(attrs)}/>'

ROOM_PHOTOS = {"privacy": "exterior-03", "ground": "living-02", "garden": "pool-07",
               "upper": "bedroom-09", "roof": "roof-01", "basement": "basement-02"}  # slugs from locales/photos.json
GALLERY = DATA["gallery"]["photos"]
for _shot in GALLERY:
    if _shot["category"] not in INTERIOR["en"]["gallery_categories"] or _shot["photo"] not in PHOTOS:
        raise ValueError(f"Invalid gallery entry: {_shot['photo']}")
for _slug in list(ROOM_PHOTOS.values()) + [x["photo"] for x in NEIGHBOURHOOD] + list(MAP_PHOTOS):
    if _slug not in PHOTOS:
        raise ValueError(f"Unknown room photo: {_slug}")

def interior_section(code, msg):
    data = INTERIOR[code]
    cards = []
    for card in data["cards"]:
        photo = ROOM_PHOTOS.get(card["id"])
        img = picture(photo, code, "(max-width:700px) 82vw, 30vw") if photo else (
            f'<div class="img-placeholder" role="img" aria-label="{escape(data["placeholder_label"])}">'
            f'{PLACEHOLDER_ICON}<span>{escape(data["placeholder_label"])}</span></div>')
        cards.append(
            f'<article>{img}<h3>{escape(card["title"])}</h3><p>{escape(card["text"])}</p>'
            '<ul>' + "".join(f"<li>{escape(x)}</li>" for x in card["points"]) + "</ul></article>"
        )
    return (
        '<section class="interior" id="villa-ici" aria-labelledby="h-villa-ici"><div class="head">'
        f'<div><p class="eyebrow">{escape(data["eyebrow"])}</p><h2 id="h-villa-ici">{escape(data["h2"])}</h2></div>'
        f'<div><p>{escape(data["intro"])}</p></div></div><div class="room-grid" id="room-grid">{"".join(cards)}</div>'
        f'<p aria-hidden="true" class="room-count" id="room-count">1 / {len(cards)}</p>'
        + room_tiles(code) +
        f'<div class="independent"><div><h3>{escape(data["independent_title"])}</h3><p>{escape(data["independent_text"])}</p></div>'
        '<ul>' + "".join(f"<li>{escape(x)}</li>" for x in data["independent_points"]) + "</ul></div>"
        f'<div class="spec-request"><p>{escape(data["spec_note"])}</p>'
        f'<a class="cta" data-topic="specs" href="#iletisim">{escape(data["spec_cta"])}</a></div></section>'
    )

PLACEHOLDER_ICON = ('<svg aria-hidden="true" viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" '
                    'stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="1"/>'
                    '<circle cx="9" cy="10" r="1.6"/><path d="M21 16l-5-5-8 8"/></svg>')
MOON_ICON = ('<svg aria-hidden="true" viewBox="0 0 24 24" width="34" height="34" fill="none" stroke="currentColor" '
             'stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg>')

def light_block(code):
    """Full-width light block. mode "time_of_day": the gallery void through five
    times of day (a visualisation, labelled). mode "photo": a single approved render.
    Without either, a night-toned placeholder marks the spot."""
    block = DATA.get("light_block") or {}
    data = INTERIOR[code]
    label = f'<span class="render-label">{escape(data["render_label"])}</span>' if block.get("is_render") else ""
    caption = lambda key: f'<figcaption><span class="eyebrow">{escape(data["light_eyebrow"])}</span>{escape(data[key])}</figcaption>'
    if block.get("mode") == "time_of_day":
        slides = block["slides"]
        imgs = "".join(
            picture(s["photo"], code, "100vw", zoom=False, alt=None if i == 0 else "").replace(
                "<img ", f'<img data-hour="{s["hour"]}" ' + ('aria-hidden="true" ' if i else ""), 1)
            for i, s in enumerate(slides))
        ticks = "".join(f'<span>{escape(t)} <b>{s["hour"]:02d}</b></span>' for t, s in zip(data["tod_times"], slides))
        names = json.dumps(data["tod_times"], ensure_ascii=False).replace('"', "&quot;")
        ui = (f'<div class="tod-ui"><p class="tod-time" aria-hidden="true">{slides[0]["hour"]:02d}:00<small>{escape(data["tod_times"][0])}</small></p>'
              f'<div class="tod-bar"><button class="tod-play" type="button" data-play="{escape(data["tod_play"])}" data-pause="{escape(data["tod_pause"])}" '
              f'aria-label="{escape(data["tod_play"])}"></button>'
              f'<input class="tod-range" type="range" min="0" max="{len(slides) - 1}" step="0.01" value="0" aria-label="{escape(data["tod_slider"])}"></div>'
              f'<div class="tod-ticks">{ticks}</div></div>')
        return (f'<figure class="light-block tod" data-names="{names}">{label}<div class="tod-stage">{imgs}</div>'
                + caption("tod_text") + ui + '</figure>')
    photo = block.get("photo")
    if photo:
        return f'<figure class="light-block">{label}{picture(photo, code, "100vw", zoom=False, alt=data["light_text"])}' + caption("light_text") + '</figure>'
    return (f'<figure class="light-block is-placeholder"><div class="light-placeholder" role="img" aria-label="{escape(data["light_placeholder"])}">'
            f'{MOON_ICON}<span>{escape(data["light_placeholder"])}</span></div>' + caption("light_text") + '</figure>')

def gallery_data(code, msg):
    photos = [{"src": f"/images/{g['photo']}-1024.webp", "srcset": photo_srcset(g["photo"]),
               "full": f"/images/{g['photo']}-full.webp", "alt": PHOTO_ALT[code][PHOTOS[g["photo"]]["alt"]],
               "category": g["category"]} for g in GALLERY]
    data = {"photos": photos, "categories": INTERIOR[code]["gallery_categories"]}
    return '<script id="gallery-data" type="application/json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>"

ROOM_TOUR = {
    "entrance": ["hall-03", "hall-02", "hall-01"],
    "living": ["living-02", "living-01", "living-05", "living-06", "living-07", "living-03"],
    "kitchen": ["kitchen-01", "kitchen-02"],
    "stairs": ["stairs-02", "stairs-03", "stairs-01", "stairs-04", "gallery-06"],
    "gallery": ["gallery-01", "gallery-02", "gallery-03", "gallery-04", "gallery-05"],
    "bedrooms": ["bedroom-09", "bedroom-10", "bedroom-11", "bedroom-03", "bedroom-01", "bedroom-02",
                 "bedroom-04", "bedroom-05", "bedroom-06", "bedroom-07", "bedroom-08"],
    "dressing": ["dressing-03", "dressing-01", "dressing-02", "dressing-04", "dressing-05"],
    "bathrooms": ["bath-04", "bath-03", "bath-05", "bath-01", "bath-02", "bath-06", "bath-07"],
    "roof": ["roof-01", "roof-02", "roof-03"],
    "basement": ["basement-02", "basement-01"],
}
OLIVE_PHOTOS = ("bedroom-10", "view-01")
if [r["id"] for r in INTERIOR["en"]["rooms"]] != list(ROOM_TOUR) or any(x not in PHOTOS for v in ROOM_TOUR.values() for x in v):
    raise ValueError("ROOM_TOUR and locales/interior rooms differ")
for _d in INTERIOR["en"]["details"]:
    if f"detail-{_d['id']}" not in PHOTOS:
        raise ValueError(f"Missing detail photo: detail-{_d['id']}")

def room_tiles(code):
    """Room-by-room photo tiles, shown inside the "Inside the villas" section
    below the floor-by-floor cards."""
    data = INTERIOR[code]
    tiles, sets = [], {}
    for room in data["rooms"]:
        slugs = ROOM_TOUR[room["id"]]
        sets[room["id"]] = [{"full": f"/images/{x}-full.webp", "alt": PHOTO_ALT[code][PHOTOS[x]["alt"]]} for x in slugs]
        img = picture(slugs[0], code, "(max-width:700px) 70vw, 20vw").replace("<img ", f'<img data-set="{room["id"]}" ', 1)
        count = data["tour_photos"].replace("{n}", str(len(slugs)))
        tiles.append(f'<article class="tour-tile">{img}<h3>{escape(room["title"])}</h3>'
                     f'<p>{escape(room["text"])}</p><span class="tour-count">{escape(count)}</span></article>')
    sets["maps"] = [{"full": f"/images/{x}-full.webp", "alt": PHOTO_ALT[code][PHOTOS[x]["alt"]]} for x in MAP_PHOTOS]
    sets_json = json.dumps(sets, ensure_ascii=False).replace("<", "\\u003c")
    return (f'<div class="room-tour" id="oda-oda"><div class="head"><div><h3 id="h-tour">{escape(data["tour_eyebrow"])}</h3></div>'
            f'<div><p>{escape(data["tour_intro"])}</p></div></div>'
            f'<div class="tour-grid">{"".join(tiles)}</div><script id="room-sets" type="application/json">{sets_json}</script></div>')

def room_tour(code):
    """Materials and craftsmanship, then the olive-grove block."""
    data = INTERIOR[code]
    details = "".join(
        f'<figure>{picture("detail-" + d["id"], code, "(max-width:700px) 45vw, 22vw")}<figcaption>{escape(d["title"])}</figcaption></figure>'
        for d in data["details"])
    olive = (f'<section class="olive-block spread" aria-labelledby="h-olive"><div><p class="eyebrow">{escape(data["olive_eyebrow"])}</p>'
             f'<h2 id="h-olive">{escape(data["olive_h2"])}</h2><p>{escape(data["olive_text"])}</p>'
             f'{picture(OLIVE_PHOTOS[1], code, "(max-width:700px) 90vw, 40vw")}</div>'
             f'<div>{picture(OLIVE_PHOTOS[0], code, "(max-width:700px) 90vw, 45vw")}</div></section>')
    return (f'<section class="details" aria-labelledby="h-details"><p class="eyebrow">{escape(data["details_eyebrow"])}</p>'
            f'<h2 id="h-details">{escape(data["details_h2"])}</h2><div class="details-grid">{details}</div></section>' + olive)

# ---------------------------------------------------------------------------
# Floor plans: images in locales/photos.json (room "plan"), area schedule in
# villas.json → plans, labels in locales/plans/<code>.json. Hidden until a
# plan image is listed; only figures read from the plans are entered.
# ---------------------------------------------------------------------------
PLANS = DATA.get("plans", {"items": [], "rooms": {}, "gross_m2": {}})
PLAN_LABELS = {item["code"]: json.loads((ROOT / f"locales/plans/{item['code']}.json").read_text()) for item in LOCALES}
for _code, _l in PLAN_LABELS.items():
    if _l.keys() != PLAN_LABELS["en"].keys() or _l["rooms"].keys() != PLAN_LABELS["en"]["rooms"].keys() \
            or _l["floors"].keys() != PLAN_LABELS["en"]["floors"].keys():
        raise ValueError(f"Plan labels differ from English: {_code}")
for _item in PLANS["items"]:
    if _item["slug"] not in PHOTOS or _item["kind"] not in {"floor_plan", "site_plan"} or _item.get("type") not in {"a", "b", None}:
        raise ValueError(f"Invalid plan entry: {_item}")
for _t, _floors in PLANS["rooms"].items():
    for _floor, _rooms in _floors.items():
        if _floor not in PLAN_LABELS["en"]["floors"] or any(r[0] not in PLAN_LABELS["en"]["rooms"] for r in _rooms):
            raise ValueError(f"Unknown floor or room key in plans.rooms.{_t}.{_floor}")

def area(value, code):
    value = round(value, 2)
    return escape(number(int(value) if value == int(value) else value, code)) + "&nbsp;m²"

def plans_section(msg, code):
    items = PLANS["items"]
    if not items:
        return ""
    lab = PLAN_LABELS[code]
    figures = "".join(
        f'<figure>{picture(it["slug"], code, "(max-width:700px) 92vw, 46vw")}'
        f'<figcaption>{escape(it["label"]) + " · " if it.get("label") else ""}{escape(lab["kind_" + it["kind"]])}'
        + (f' · {escape(msg["type_" + it["type"]])}' if it.get("type") else "") + '</figcaption></figure>'
        for it in items)
    tables = []
    for t in "ab":
        floors = PLANS["rooms"].get(t) or {}
        if not floors:
            continue
        body, net = [], 0.0
        for floor, rooms in floors.items():
            subtotal = sum(r[1] for r in rooms)
            net += subtotal
            body.append(f'<tr class="floor"><th scope="rowgroup" colspan="2">{escape(lab["floors"][floor])}</th></tr>')
            body += [f'<tr><th scope="row">{escape(lab["rooms"][r[0]])}</th><td>{area(r[1], code)}</td></tr>' for r in rooms]
            body.append(f'<tr class="sub"><th scope="row">{escape(lab["floor_total"])}</th><td>{area(subtotal, code)}</td></tr>')
        body.append(f'<tr class="total"><th scope="row">{escape(lab["net_total"])}</th><td>{area(net, code)}</td></tr>')
        gross = PLANS["gross_m2"].get(t)
        if gross:
            body.append(f'<tr class="total"><th scope="row">{escape(lab["gross_total"])}</th><td>{area(gross, code)}</td></tr>')
        tables.append(f'<div><h4>{escape(msg["type_" + t])}</h4><table class="schedule"><thead><tr><th scope="col">{escape(lab["room"])}</th>'
                      f'<th scope="col">{escape(lab["area"])}</th></tr></thead><tbody>{"".join(body)}</tbody></table></div>')
    schedule = (f'<h3 class="schedule-h">{escape(lab["schedule"])}</h3><div class="schedule-grid">{"".join(tables)}</div>') if tables else ""
    return (f'<div class="plans" id="planlar"><p class="eyebrow">{escape(lab["eyebrow"])}</p><h3 class="plans-h">{escape(lab["heading"] if tables else lab["heading_plans"])}</h3>'
            f'<p>{escape(lab["intro"])}</p><div class="plan-grid">{figures}</div>{schedule}<p class="note">{escape(lab["note"])}</p></div>')

HERO_PHOTO = "pool-06"
SCHEMA_PHOTOS = ("pool-06", "aerial-12", "exterior-02", "living-02", "bedroom-09", "roof-01")

def image_schema(msg, code, url):
    """WebPage JSON-LD listing the main project photos as ImageObjects."""
    images = [{"@type": "ImageObject", "contentUrl": f"{ORIGIN}/images/{x}-full.webp", "width": PHOTOS[x]["width"],
               "height": PHOTOS[x]["height"], "caption": PHOTO_ALT[code][PHOTOS[x]["alt"]]} for x in SCHEMA_PHOTOS]
    data = {"@context": "https://schema.org", "@type": "WebPage", "name": msg["page_title"], "url": url,
            "inLanguage": code, "primaryImageOfPage": images[0], "image": images}
    return f'<script type="application/ld+json">{json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")}</script>'

LOCATION_PHOTO = "aerial-12"
AREA_PHOTO = "aerial-09"

def page_images(page, code):
    first = GALLERY[0]["photo"]
    page = page.replace("@@HERO_IMG@@", picture(HERO_PHOTO, code, "(orientation: portrait) 150vh, 100vw", lazy=False, cls="cover", zoom=False))
    page = page.replace("@@LOCATION_IMG@@", picture(LOCATION_PHOTO, code, "(max-width:1260px) 92vw, 1160px"))
    page = page.replace("@@AREA_IMG@@", picture(AREA_PHOTO, code, "(max-width:700px) 92vw, 40vw", cls="area-photo"))
    frame = picture(first, code, "(max-width: 1260px) 92vw, 1160px", zoom=True).replace("<img ", '<img id="frame" ', 1)
    page = page.replace("@@GALLERY_FRAME@@", frame)
    return page.replace("@@GALLERY_POSITION@@", f"1 / {len({g['photo'] for g in GALLERY})}")

guides = {}
privacy_messages = {}
for locale in LOCALES:
    code = locale["code"]
    guides[code] = json.loads((ROOT / f"locales/guide/{code}.json").read_text())
    check_guide(code, guides[code])

OPTIONAL_KEYS = set()
catalogues = {}
for locale in LOCALES:
    code = locale["code"]
    messages = json.loads((ROOT / f"locales/{code}.json").read_text())
    # Keys being rolled out English-first may be missing in other languages.
    if (messages.keys() | OPTIONAL_KEYS) != (REFERENCE.keys() | OPTIONAL_KEYS) or any(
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
    language_menu = sub_language_menu(code, messages, page_path)
    page = page.replace("@@INTERIOR@@", interior_section(code, messages))
    page = page.replace("@@ROOM_TOUR@@", room_tour(code))
    page = page.replace("@@LIGHT_BLOCK@@", light_block(code))
    page = page_images(page, code)
    page = page.replace("@@OVERVIEW_SENTENCE@@", f'<p>{escape(INTERIOR[code]["overview_sentence"])}</p>')
    page = page.replace("@@SPECS_OPTION@@", f'<option value="specs">{escape(INTERIOR[code]["topic_specs"])}</option>')
    page = page.replace("@@EXTRA_FAQ@@", f'<details><summary>{escape(INTERIOR[code]["faq_q"])}</summary><p>{escape(INTERIOR[code]["faq_a"])}</p></details>')
    page = page.replace("@@H1_KEYWORD@@", f'<span class="h1-key">{escape(messages["h1_keyword"])}</span>' if messages.get("h1_keyword") else "")
    page = page.replace("@@TYPE_COMPARISON@@", type_comparison(messages, code))
    page = page.replace("@@PLANS@@", plans_section(messages, code))
    page = page.replace("@@VILLA_LIST@@", villa_list(messages, code))
    page = page.replace("@@RESIDENTS@@", residents_section(messages, code))
    page = page.replace("@@DELIVERY@@", delivery(messages, code))
    page = page.replace("@@LOCATION_GUIDE@@", location_guide(messages, code))
    page = page.replace("@@WHATSAPP_CTA@@", whatsapp_cta(messages))
    page = page.replace("@@LIFESTYLE_MAP@@", lifestyle_map(messages, code))
    page = page.replace("@@WHY_CARDS@@", why_cards(messages, code))
    page = page.replace("@@NEIGHBOURHOOD_GALLERY@@", neighbourhood_gallery(messages, code))
    page = page.replace("@@STRAIGHT_LINE@@", straight_line_panel(messages, code))
    page = page.replace("@@NBG_MENU@@", nbg_menu(messages))
    page = page.replace("@@SALES_CONTACT@@", sales_contact(messages, code))
    page = page.replace("@@VILLA_OPTIONS@@", "".join(
        f'<option value="{n}">{escape(messages["villa"])} {n:02d}</option>' for n in range(1, 11)
    ))
    page = page.replace("@@GUIDE_LINK@@", f'<a class="guide-link" href="{guide_path(code)}">{escape(guides[code]["home_link_label"])}</a>'
                        f'<a class="guide-link" href="{buying_path(code)}">{escape(BUYING[code]["footer_link"])} →</a>')
    page = page.replace("@@FOOTER@@", footer(code, partners[code]["footer"], True))
    page = page.replace("@@PRIVACY_LINK@@", privacy_link(code))
    page = page.replace("@@FOOTER_CSS@@", FOOTER_CSS)
    page = page.replace("@@LANG@@", code)
    page = page.replace("@@LANGUAGE_MENU@@", language_menu)
    links += social_tags(code, messages["page_title"], messages["meta_description"], absolute(code))
    page = page.replace("@@SEO@@", "\n".join(links + [faq_schema(messages, (INTERIOR[code]["faq_q"], INTERIOR[code]["faq_a"])),
                                                      image_schema(messages, code, absolute(code))]))
    page = page.replace('<script id="page-copy"', gallery_data(code, messages) + '<script id="page-copy"')
    page = page.replace(
        "@@PAGE_COPY@@",
        json.dumps(messages, ensure_ascii=False).replace("<", "\\u003c"),
    )
    if "@@" in page or TOKEN.search(page):
        raise ValueError(f"Unresolved template marker: {code}")
    target = ROOT / page_path(code).strip("/") if code != DEFAULT else ROOT
    target.mkdir(exist_ok=True)
    (target / "index.html").write_text(page, encoding="utf-8")
    guide_dir = ROOT / guide_path(code).strip("/")
    guide_dir.mkdir(parents=True, exist_ok=True)
    guide_page = build_guide(code, messages, guides[code])
    if "@@" in guide_page:
        raise ValueError(f"Unresolved marker in guide: {code}")
    (guide_dir / "index.html").write_text(guide_page, encoding="utf-8")
    buying_page = build_buying(code, messages, BUYING[code])
    if "@@" in buying_page:
        raise ValueError(f"Unresolved marker in buyer's guide: {code}")
    buying_dir = ROOT / buying_path(code).strip("/")
    buying_dir.mkdir(parents=True, exist_ok=True)
    (buying_dir / "index.html").write_text(buying_page, encoding="utf-8")
    partner_dir = ROOT / partner_path(code).strip("/")
    partner_dir.mkdir(parents=True, exist_ok=True)
    partner_page = build_partner(code, messages, partners[code])
    if "@@" in partner_page:
        raise ValueError(f"Unresolved marker in partner page: {code}")
    (partner_dir / "index.html").write_text(partner_page, encoding="utf-8")
    privacy_messages[code] = messages

# Privacy pages are rendered last so the other pages' output does not shift while they are hidden.
for code, messages in privacy_messages.items():
    privacy_page = build_privacy(code, messages, PRIVACY[code])
    if "@@" in privacy_page:
        raise ValueError(f"Unresolved marker in privacy page: {code}")
    live = ROOT / privacy_path(code).strip("/") / "index.html"
    target = live if PRIVACY_ON else ROOT / ".preview" / privacy_path(code).strip("/") / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(privacy_page, encoding="utf-8")
    if not PRIVACY_ON and live.exists():
        live.unlink()  # unpublished again: take the live page down

# 404 page: one static file; a small script switches to the visitor's language
# (from the path prefix, then the browser language; the default locale otherwise).
NOT_FOUND = json.loads((ROOT / "locales/notfound.json").read_text())
if set(NOT_FOUND) != {i["code"] for i in LOCALES} or any(v.keys() != NOT_FOUND["en"].keys() for v in NOT_FOUND.values()):
    raise ValueError("locales/notfound.json must cover every language with the same keys.")
nf = NOT_FOUND[DEFAULT]
nf_data = {c: dict(v, home_href=page_path(c)) for c, v in NOT_FOUND.items()}
NF_CSS = (".nf{min-height:60vh;display:flex;flex-direction:column;justify-content:center;max-width:720px}"
          ".nf h1{font-size:clamp(2.4rem,5vw,4.2rem);margin:10px 0 22px}.nf p{color:#4b5348;max-width:52ch}"
          ".nf-links{display:flex;flex-wrap:wrap;gap:12px 28px;margin-top:18px}.nf-links a{display:inline-block;padding:9px 0;font-size:12px;letter-spacing:.14em;text-transform:uppercase}")
nf_script = (
    "(()=>{const d=JSON.parse(document.getElementById('nf-data').textContent);"
    "const seg=location.pathname.split('/')[1];const nav=(navigator.language||'').slice(0,2);"
    "const c=d[seg]?seg:(d[nav]?nav:'" + DEFAULT + "');const t=d[c];document.documentElement.lang=c;document.title=t.title;"
    "document.querySelectorAll('[data-nf]').forEach(e=>{e.textContent=t[e.dataset.nf]});"
    "document.querySelectorAll('[data-nf-href]').forEach(e=>{e.href=t.home_href+e.dataset.nfHref});})();"
)
(ROOT / "404.html").write_text(
    f'<!DOCTYPE html>\n<html lang="{DEFAULT}">\n<head>\n<meta charset="utf-8"/>\n'
    '<meta content="width=device-width,initial-scale=1" name="viewport"/>\n<meta content="noindex" name="robots"/>\n'
    f'<title>{escape(nf["title"])}</title>\n<link href="/favicon.svg" rel="icon" type="image/svg+xml"/>\n'
    f'<style>{STYLE}{GUIDE_CSS}{NF_CSS}</style>\n</head>\n<body>\n'
    '<header class="guide-head"><a class="brand" data-nf-href="" href="/">KAYASIS</a></header>\n'
    f'<main class="guide nf"><p class="eyebrow" data-nf="eyebrow">{escape(nf["eyebrow"])}</p><h1 data-nf="h1">{escape(nf["h1"])}</h1>'
    f'<p data-nf="text">{escape(nf["text"])}</p><div class="nf-links">'
    f'<a data-nf="home" data-nf-href="" href="/">{escape(nf["home"])}</a>'
    f'<a data-nf="villas" data-nf-href="#villalar" href="/#villalar">{escape(nf["villas"])}</a>'
    f'<a data-nf="contact" data-nf-href="#iletisim" href="/#iletisim">{escape(nf["contact"])}</a></div></main>\n'
    '<script id="nf-data" type="application/json">' + json.dumps(nf_data, ensure_ascii=False).replace("<", "\\u003c") + "</script>\n"
    f"<script>{nf_script}</script>\n</body>\n</html>\n", encoding="utf-8")

# Remove output left over from an earlier default language: the default locale's
# own /<code>/ folder (served by a redirect to /) and other locales' pages that
# used to sit at the site root. Only folders holding generated index.html files go.
def _generated_only(folder):
    return folder.is_dir() and all(f.name == "index.html" for f in folder.rglob("*") if f.is_file())

expected_root = {p.strip("/").split("/")[0] for c in [DEFAULT] for p in (guide_path(c), buying_path(c), partner_path(c), privacy_path(c))}
stale = [ROOT / DEFAULT]
for locale in LOCALES:
    if locale["code"] == DEFAULT:
        continue
    for slug in (SLUGS[locale["code"]], BUYING[locale["code"]]["slug"], PARTNER_SLUGS[locale["code"]], PRIVACY[locale["code"]]["slug"]):
        if slug not in expected_root:
            stale.append(ROOT / slug)
for folder in stale:
    if _generated_only(folder):
        shutil.rmtree(folder)

SITEMAP = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML = "http://www.w3.org/1999/xhtml"
IMAGE_NS = "http://www.google.com/schemas/sitemap-image/1.1"
ET.register_namespace("", SITEMAP)
ET.register_namespace("xhtml", XHTML)
ET.register_namespace("image", IMAGE_NS)
urlset = ET.Element(f"{{{SITEMAP}}}urlset")
SITEMAP_PAGES = [absolute, lambda c: ORIGIN + guide_path(c), lambda c: ORIGIN + buying_path(c), lambda c: ORIGIN + partner_path(c)]
if PRIVACY_ON:
    SITEMAP_PAGES.append(lambda c: ORIGIN + privacy_path(c))
for url_of in SITEMAP_PAGES:
    for locale in LOCALES:
        item = ET.SubElement(urlset, f"{{{SITEMAP}}}url")
        ET.SubElement(item, f"{{{SITEMAP}}}loc").text = url_of(locale["code"])
        for alternate in LOCALES + [{"code": "x-default"}]:
            alt_code = alternate["code"]
            ET.SubElement(item, f"{{{XHTML}}}link", {
                "rel": "alternate",
                "hreflang": alt_code,
                "href": url_of(DEFAULT if alt_code == "x-default" else alt_code),
            })
        if url_of is absolute:
            for slug in dict.fromkeys([HERO_PHOTO] + [x["photo"] for x in GALLERY]):
                image = ET.SubElement(item, f"{{{IMAGE_NS}}}image")
                ET.SubElement(image, f"{{{IMAGE_NS}}}loc").text = f"{ORIGIN}/images/{slug}-full.webp"
ET.indent(urlset)
(ROOT / "sitemap.xml").write_bytes(ET.tostring(urlset, encoding="utf-8", xml_declaration=True))
(ROOT / "robots.txt").write_text(
    f"User-agent: *\nAllow: /\nDisallow: /locales/\nDisallow: /scripts/\n\nSitemap: {ORIGIN}/sitemap.xml\n"
)
print(f"Built {len(LOCALES)} landing pages, {len(LOCALES)} location guides, {len(LOCALES)} buyer’s guides and {len(LOCALES)} partner pages.")
