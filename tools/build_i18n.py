#!/usr/bin/env python3
"""Generate it/index.html and de/index.html from the English index.html.

Usage (from the repository root):  python3 tools/build_i18n.py
English index.html is the single source of truth: edit it, then rerun this script.
"""
import html as H, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from i18n_it import IT, IT_OCC, IT_JS, IT_HEAD
from i18n_de import DE, DE_OCC, DE_JS, DE_HEAD
from i18n_zh import ZH, ZH_OCC, ZH_JS, ZH_HEAD
from i18n_ar import AR, AR_OCC, AR_JS, AR_HEAD

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://serenohospitality.com"
LANGS = {"it": (IT, IT_OCC, IT_JS, IT_HEAD), "de": (DE, DE_OCC, DE_JS, DE_HEAD),
         "zh": (ZH, ZH_OCC, ZH_JS, ZH_HEAD), "ar": (AR, AR_OCC, AR_JS, AR_HEAD)}
LOCALES = {"en": "en_US", "it": "it_IT", "de": "de_DE", "zh": "zh_CN", "ar": "ar_SA"}
EXTRA_FONTS = {
    "zh": "&family=Noto+Serif+SC:wght@400;500;600&family=Noto+Sans+SC:wght@300;400;500",
    "ar": "&family=Amiri:ital,wght@0,400;0,700;1,400&family=Noto+Sans+Arabic:wght@300;400;500;600",
}
src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
FAQ_Q = ["How long does a typical engagement last?", "Do you work on-site or remotely?", "What is the investment level?",
         "What types of properties do you work with?", "Can you work with the existing team?", "What happens after the engagement ends?"]
FAQ_A_START = ["Engagements typically range", "Both. Every", "Engagements are structured", "Independent and family-owned luxury",
               "Absolutely — that is", "You retain all"]
NUMERIC = re.compile(r"^[\d.,+%#★\s/-]+$|^[+]$")

def norm(s): return " ".join(H.unescape(s).split())

def build(lang):
    tr, occ, js, hd = LANGS[lang]
    out = src
    missing = []
    # ---- body text nodes
    bs = out.index("<body"); be = out.rindex("<script", bs)
    body = out[bs:be]
    counts = {}
    def node(m):
        raw = m.group(1)
        core = norm(raw)
        if not core: return m.group(0)
        n = counts.get(core, 0); counts[core] = n + 1
        t = occ.get((core, n)) if (core, n) in occ else tr.get(core)
        if t is None:
            if not NUMERIC.match(core) and core not in ("EN", "IT", "DE", "中文", "العربية", "FAQ"): missing.append(core)
            return m.group(0)
        lead = raw[:len(raw) - len(raw.lstrip())]; trail = raw[len(raw.rstrip()):]
        if t.startswith("^"): t = t[1:]; lead = ""
        if t.endswith("$"): t = t[:-1]; trail = ""
        return ">" + lead + H.escape(t, quote=False) + trail + "<"
    body = re.sub(r">([^<>]+)<", node, body)
    # ---- attributes
    def attr(m):
        name, val = m.group(1), m.group(2)
        core = norm(val)
        t = tr.get(core)
        if t is None:
            if not NUMERIC.match(core) and "@" not in core and core not in ("Sereno Hospitality Partners",) and not re.match(r"^(Richard|Philippe|Marcus) ", core) and core not in ("Four Seasons Hotels & Resorts","The Ritz-Carlton","Belmond","Rocco Forte Hotels","BVLGARI Hotels & Resorts","Armani Hotels","Language"): missing.append("@" + name + ":" + core)
            return m.group(0)
        return f'{name}="{H.escape(t, quote=True)}"'
    body = re.sub(r'\b(alt|placeholder|aria-label)="([^"]*)"', attr, body)
    # switcher: current language
    body = body.replace(' aria-current="true">EN<', '>EN<')
    body = re.sub(r'(hreflang="%s")>' % re.escape(hd["lang"]), r'\1 aria-current="true">', body, count=1)
    out = out[:bs] + body + out[be:]
    # ---- form script strings
    for k, v in js.items(): out = out.replace(f"'{k}'", "'" + v.replace("'", "\\'") + "'")
    # ---- assets: absolute paths from the language folder
    out = out.replace('src="logos/', 'src="/logos/').replace('src="images/', 'src="/images/')
    out = out.replace("url('images/", "url('/images/").replace('href="favicon.svg"', 'href="/favicon.svg"')
    # ---- head
    url = SITE + hd["path"]
    dirattr = ' dir="rtl"' if hd.get("dir") == "rtl" else ""
    out = out.replace('<html lang="en">', f'<html lang="{hd["lang"]}"{dirattr}>', 1)
    if lang in EXTRA_FONTS: out = out.replace("&display=swap", EXTRA_FONTS[lang] + "&display=swap", 1)
    out = re.sub(r"<title>.*?</title>", f"<title>{H.escape(hd['title'], quote=False)}</title>", out, 1, flags=re.S)
    out = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + H.escape(hd["description"]) + m.group(2), out, 1)
    out = out.replace(f'<link rel="canonical" href="{SITE}/">', f'<link rel="canonical" href="{url}">', 1)
    out = out.replace(f'<meta property="og:url" content="{SITE}/">', f'<meta property="og:url" content="{url}">', 1)
    out = re.sub(r'(<meta property="og:title" content=")[^"]*(")', lambda m: m.group(1) + H.escape(hd["title"]) + m.group(2), out, 1)
    out = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + H.escape(hd["og_description"]) + m.group(2), out, 1)
    out = re.sub(r'(<meta name="twitter:title" content=")[^"]*(")', lambda m: m.group(1) + H.escape(hd["title"]) + m.group(2), out, 1)
    out = re.sub(r'(<meta name="twitter:description" content=")[^"]*(")', lambda m: m.group(1) + H.escape(hd["tw_description"]) + m.group(2), out, 1)
    out = out.replace('<meta property="og:locale" content="en_US">', f'<meta property="og:locale" content="{hd["ogloc"]}">', 1)
    alts = "\n    ".join(f'<meta property="og:locale:alternate" content="{v}">' for k, v in LOCALES.items() if v != hd["ogloc"])
    out = re.sub(r'(?:<meta property="og:locale:alternate" content="[^"]*">\s*)+', alts + "\n    ", out, count=1)
    # ---- JSON-LD
    page_a = {q: tr[q] for q in FAQ_Q}
    full_a = [k for k in tr if any(k.startswith(s) for s in FAQ_A_START)]
    def ld(m):
        d = json.loads(m.group(1))
        t = d["@type"]
        if t == "ProfessionalService":
            d["description"] = hd["jsonld_description"]; d["slogan"] = hd["slogan"]
            d["mainEntityOfPage"] = url
            d["knowsAbout"] = hd["knows"]; d["audience"]["audienceType"] = hd["audience"]
            d["hasOfferCatalog"]["name"] = hd["catalog"]
            for i, it in enumerate(d["hasOfferCatalog"]["itemListElement"]):
                it["itemOffered"]["name"] = hd["services"][i]; it["itemOffered"]["description"] = hd["service_desc"][i]
            d["serviceType"] = [hd["knows"][i] for i in (0, 1, 2, 3, 6)]
            for i, f in enumerate(d["founder"]):
                f["jobTitle"] = hd["founding"]; f["description"] = hd["person"][i]
        elif t == "WebSite":
            d["description"] = hd["webdesc"]; d["inLanguage"] = hd["lang"]
        elif t == "FAQPage":
            for i, q in enumerate(d["mainEntity"]):
                q["name"] = tr[FAQ_Q[i]]
                q["acceptedAnswer"]["text"] = next(tr[k] for k in full_a if k.startswith(FAQ_A_START[i]))
        return '<script type="application/ld+json">\n    ' + json.dumps(d, ensure_ascii=False, indent=2).replace("\n", "\n    ") + "\n    </script>"
    out = re.sub(r'<script type="application/ld\+json">\s*(\{.*?\})\s*</script>', ld, out, flags=re.S)
    os.makedirs(os.path.join(ROOT, lang), exist_ok=True)
    open(os.path.join(ROOT, lang, "index.html"), "w", encoding="utf-8").write(out)
    return sorted(set(missing))

for lang in LANGS:
    m = build(lang)
    print(lang, "untranslated:", m if m else "none")
