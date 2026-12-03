#!/usr/bin/env python3
"""build.py - static generator for Bhubaneswar Dental & Skin Care index (Netlify, deploy once).
Zero dependencies. Run:  python3 build.py   (needs data.csv beside it)
"""
import csv, json, os, html, re, hashlib, random, shutil, urllib.request, datetime

# ---------------- CONFIG ----------------
DOMAIN = "https://bbsr-dentalcare.netlify.app"
SITE_NAME = "Bhubaneswar Dental & Skin Care – Verified Clinic & Treatment Cost Index"
INDEXNOW_KEY = "7eb957f3545445daae0adcbab99f28df"
# Your own WhatsApp number, country code first, digits only (e.g. 919876543210)
EMPIRE_WHATSAPP = os.environ.get("EMPIRE_WHATSAPP", "919999999999")
# Optional share-to-unlock coupon. Leave "" unless a clinic has agreed to honour it.
COUPON_CODE = os.environ.get("COUPON_CODE", "")
COUPON_TEXT = "extra ₹150 OFF consultation/scan"
SISTERS = [("Home Repair", "https://bbsr-homefix.netlify.app/"),
           ("PG Finder", "https://bbsr-pgfinder.netlify.app/"),
           ("Packers & Movers", "https://bbsr-packers.netlify.app/"),
           ("Interiors", "https://bbsr-interiors.netlify.app/")]
CHUNK = 4000
OUT = "dist"

TODAY = datetime.date.today()
TODAY_ISO = TODAY.isoformat()
TODAY_NICE = TODAY.strftime("%d %b %Y")
SEASON = {12: "Winter dry-skin & lip care season", 1: "Winter dry-skin & lip care season",
          2: "Winter dry-skin & lip care season", 3: "Pre-summer skin & sun-protection season",
          4: "Summer heat & sun-tan care season", 5: "Summer heat & sun-tan care season",
          6: "Monsoon fungal-infection & hair-fall care season", 7: "Monsoon fungal-infection & hair-fall care season",
          8: "Monsoon fungal-infection & hair-fall care season", 9: "Post-monsoon skin & scalp care season",
          10: "Festival-season smile & skin care period", 11: "Festival-season smile & skin care period"}[TODAY.month]

esc = html.escape
def slugify(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
def digits(s): return re.sub(r"\D", "", s or "")
def inr(n): return "₹" + format(int(n), ",")
def jd(o): return json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
def write(path, text):
    full = os.path.join(OUT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f: f.write(text)
def prices(pr):
    n = [int(x.replace(",", "")) for x in re.findall(r"\d[\d,]*", pr or "")]
    if not n: return 0, 0
    return min(n), max(n)

CSS = r"""
*{box-sizing:border-box}body{margin:0;font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#0f172a;background:#f8fafc;padding-bottom:76px}
a{color:#15803d}.w{max-width:760px;margin:0 auto;padding:14px}
h1{font-size:1.55rem;line-height:1.25;margin:.4rem 0 .6rem}h2{font-size:1.2rem;margin:1.4rem 0 .6rem}
.badge{display:inline-block;background:#dcfce7;color:#166534;border-radius:99px;padding:2px 10px;font-size:.78rem;font-weight:600;margin:0 6px 6px 0}
.ans{background:#fff;border-left:5px solid #16a34a;padding:12px 14px;border-radius:8px;box-shadow:0 1px 3px #0001;font-size:1.02rem}
.card{background:#fff;border-radius:12px;padding:14px;margin:14px 0;box-shadow:0 1px 3px #0001}
.old{text-decoration:line-through;color:#94a3b8}.big{font-size:1.8rem;font-weight:800;color:#16a34a}
.btn{display:block;text-align:center;background:#16a34a;color:#fff!important;font-weight:700;padding:13px;border-radius:10px;text-decoration:none;margin-top:10px;border:0;width:100%;font-size:1rem}
.btn.alt{background:#0f172a}select{width:100%;padding:11px;border-radius:8px;border:1px solid #cbd5e1;font-size:1rem;margin:4px 0 10px}
table{width:100%;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid #e2e8f0;text-align:left}
.sp{border:2px dashed #16a34a;background:#f0fdf4}.lock{background:#fef9c3;border:1px dashed #ca8a04}
ul.l{padding-left:18px}.grid a{display:inline-block;margin:3px 8px 3px 0}
.bar{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:8px;background:#fff;box-shadow:0 -2px 8px #0002;z-index:9}
.bar a{flex:1;text-align:center;padding:12px;border-radius:10px;color:#fff;font-weight:700;text-decoration:none}
.bar .c{background:#0f172a}.bar .wa{background:#16a34a}
footer{font-size:.9rem;color:#475569;padding:10px 14px 20px;max-width:760px;margin:0 auto}
nav.bc{font-size:.85rem;color:#64748b}
"""

def footer_html():
    links = " · ".join(f'<a href="{u}" rel="noopener">{esc(n)}</a>' for n, u in SISTERS)
    return (f'<footer><p><strong>More Bhubaneswar portals:</strong> {links}</p>'
            f'<p>Fee ranges are indicative estimates and vary by clinic, case and materials. Always confirm the final quote with the clinic after examination. '
            f'This site is an independent listing index and does not provide medical advice.</p>'
            f'<p><a href="/">Home</a> · Updated: {TODAY_NICE}</p></footer>')

def page(title, desc, path, inner, graph, body_attrs="", script="", sticky=True):
    canon = DOMAIN + path
    ld = jd({"@context": "https://schema.org", "@graph": graph})
    bar = ""
    if sticky:
        bar = ('<div class="bar"><a class="c call-link" href="tel:">📞 Call</a>'
               '<a class="wa wa-link" href="https://wa.me/">💬 WhatsApp</a></div>')
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">'
            f'<meta name="robots" content="index, follow, max-snippet:-1"><link rel="canonical" href="{canon}">'
            f'<meta property="og:type" content="website"><meta property="og:site_name" content="{esc(SITE_NAME)}">'
            f'<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">'
            f'<meta property="og:url" content="{canon}"><meta name="twitter:card" content="summary">'
            f'<script type="application/ld+json">{ld}</script><style>{CSS}</style></head>'
            f'<body {body_attrs}>{inner}{footer_html()}{bar}{script}</body></html>')

def crumbs(items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": DOMAIN + p} for i, (n, p) in enumerate(items)]}

PAGE_JS = r"""<script>
(function(){
var b=document.body,D=b.dataset;
window.EMPIRE_ACTIVE_WA=D.defaultWa||"";
window.EMPIRE_ACTIVE_PHONE=D.defaultPhone||"";
window.EMPIRE_COUPON=window.EMPIRE_COUPON||"";
var T=JSON.parse(document.getElementById("fee-data").textContent);
window.updateLead=function(){
 var t=document.getElementById("tier"),s=document.getElementById("slot");
 var tier=t?t.value:"Standard",slot=s?s.value:"Morning";
 var fee=T[tier]||0;
 var out=document.getElementById("fee-out");
 if(out)out.textContent=fee?"₹"+fee.toLocaleString("en-IN"):"Ask clinic";
 var m="🔥 NEW PRIORITY APPOINTMENT REQUEST\n"+
  "Treatment: "+D.service+" ("+tier+" tier)\n"+
  "Area: "+D.locality+", Bhubaneswar "+D.pincode+"\n"+
  "Near: "+D.landmark+"\n"+
  "Preferred slot: "+slot+"\n"+
  "Estimated fee: "+(fee?"₹"+fee.toLocaleString("en-IN"):"to be confirmed")+"\n"+
  (window.EMPIRE_COUPON?"Coupon: "+window.EMPIRE_COUPON+"\n":"")+
  "Source: "+location.href;
 var link="https://wa.me/"+window.EMPIRE_ACTIVE_WA+"?text="+encodeURIComponent(m);
 var a=document.querySelectorAll(".wa-link");
 for(var i=0;i<a.length;i++)a[i].href=link;
 var c=document.querySelectorAll(".call-link");
 for(var j=0;j<c.length;j++)c[j].href="tel:+"+(window.EMPIRE_ACTIVE_PHONE||"").replace(/\D/g,"");
};
var sh=document.getElementById("share-btn");
if(sh){sh.addEventListener("click",function(e){
 e.preventDefault();
 var msg="Bhubaneswar "+D.service+" fee guide for "+D.locality+" ("+D.pincode+") – compare before you pay: "+location.href;
 window.open("https://wa.me/?text="+encodeURIComponent(msg),"_blank");
 var st=document.getElementById("lock-state");
 if(st)st.textContent="⏳ Unlocking…";
 setTimeout(function(){
  var code=document.getElementById("coupon-code").getAttribute("data-code");
  window.EMPIRE_COUPON=code;
  if(st)st.innerHTML="🔓 आपका कोड: <b>"+code+"</b>";
  window.updateLead();
 },2500);
});}
["tier","slot"].forEach(function(id){var e=document.getElementById(id);if(e)e.addEventListener("change",window.updateLead);});
window.updateLead();
})();
</script>"""

SIMPLE_JS = r"""<script>(function(){var b=document.body;
window.EMPIRE_ACTIVE_WA=b.dataset.defaultWa||"";window.EMPIRE_ACTIVE_PHONE=b.dataset.defaultPhone||"";window.EMPIRE_COUPON="";
window.updateLead=function(){var a=document.querySelectorAll(".wa-link");
for(var i=0;i<a.length;i++)a[i].href="https://wa.me/"+window.EMPIRE_ACTIVE_WA+"?text="+encodeURIComponent("Hello, I found you on "+location.href+" and need a dental/skin appointment in Bhubaneswar.");
var c=document.querySelectorAll(".call-link");for(var j=0;j<c.length;j++)c[j].href="tel:+"+window.EMPIRE_ACTIVE_PHONE.replace(/\D/g,"");};
window.updateLead();})();</script>"""

def sponsor_card(locality):
    msg = f"Hi, I run a clinic in {locality}, Bhubaneswar and want the featured listing on {DOMAIN}"
    wa = f"https://wa.me/{EMPIRE_WHATSAPP}?text=" + urllib.request.quote(msg)
    return (f'<div id="empire-sponsor-slot"><div class="card sp"><strong>📢 Clinic Owner? {esc(locality)} में Featured Listing</strong>'
            f'<p>This page is read by patients searching for treatment fees in {esc(locality)}. '
            f'Only one clinic is featured per locality page – this spot is currently open.</p>'
            f'<ul class="l"><li>✅ Your name, phone &amp; WhatsApp shown at the top of this page</li>'
            f'<li>✅ Patient enquiries arrive directly on your WhatsApp with treatment, slot &amp; fee pre-filled</li>'
            f'<li>✅ No per-lead commission – simple monthly fee</li></ul>'
            f'<a class="btn" href="{wa}" rel="noopener">💬 WhatsApp to claim {esc(locality)}</a></div></div>')

def main():
    with open("data.csv", mode="r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if os.path.isdir(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)

    by_loc, by_srv, by_pin, loc_pin = {}, {}, {}, {}
    for r in rows:
        by_loc.setdefault(r["locality"], []).append(r)
        by_srv.setdefault(r["service"], []).append(r)
        by_pin.setdefault(r["pincode"], []).append(r)
        loc_pin.setdefault(r["locality"], r["pincode"])
    urls = ["/"]

    # ---------- service pages ----------
    for r in rows:
        slug, svc, loc = r["slug"], r["service"], r["locality"]
        path = f"/{slug}/"
        urls.append(path)
        lo, hi = prices(r["price_range"])
        mid = (lo + hi) // 2 if hi else 0
        tiers = {"Basic": lo, "Standard": mid, "Advanced": hi}
        rng = random.Random(slug)
        same_loc = [x for x in by_loc[loc] if x["service"] != svc]
        same_srv = [x for x in by_srv[svc] if x["locality"] != loc]
        rel_a = rng.sample(same_loc, min(3, len(same_loc)))
        rel_b = rng.sample(same_srv, min(3, len(same_srv)))
        mesh = "".join(f'<li><a href="/{x["slug"]}/">{esc(x["service"])} in {esc(x["locality"])}</a></li>' for x in rel_a + rel_b)
        # deterministic daily rotation of the (honest) care-tip label only
        h = int(hashlib.md5(f"{slug}-{TODAY_ISO}".encode()).hexdigest(), 16)
        tip = ["Ask for a written estimate before starting.", "Ask whether the quote includes follow-up visits.",
               "Compare at least two clinics before you decide."][h % 3]
        title = f"{svc} in {loc}, Bhubaneswar ({r['pincode']}) – Cost {r['price_range']}"
        desc = f"{svc} cost in {loc}, Bhubaneswar {r['pincode']}: {r['price_range']}. Near {r['landmark']}. Appointment: {r['turnaround']}."
        answer = (f"{svc} in {loc}, Bhubaneswar ({r['pincode']}) typically costs {r['price_range']}. "
                  f"Clinics near {r['landmark']} usually offer appointments {r['turnaround']}. Call {r['phone']} to confirm today's fee.")
        coupon_html = ""
        if COUPON_CODE:
            coupon_html = (f'<div class="card lock"><strong>🔒 VIP कूपन कोड</strong>'
                           f'<p>अपने Bhubaneswar फैमिली / अपार्टमेंट WhatsApp ग्रुप में यह fee card शेयर करें ताकि दोस्त ज़्यादा पैसे देने से बचें – और पाएं {esc(COUPON_TEXT)}.</p>'
                           f'<a class="btn alt" id="share-btn" href="#">📲 WhatsApp ग्रुप में शेयर करें</a>'
                           f'<p id="lock-state">🔒 शेयर करने के बाद अनलॉक होगा</p>'
                           f'<span id="coupon-code" data-code="{esc(COUPON_CODE)}"></span></div>')
        else:
            coupon_html = '<span id="coupon-code" data-code=""></span>'
        faq = [{"@type": "Question", "name": r["faq_q"], "acceptedAnswer": {"@type": "Answer", "text": r["faq_a"]}}]
        graph = [
            crumbs([("Home", "/"), (f"{loc}", f"/area/{slugify(loc)}/"), (svc, path)]),
            {"@type": ["MedicalClinic", "Service"], "@id": DOMAIN + path + "#service", "name": f"{svc} in {loc}, Bhubaneswar",
             "url": DOMAIN + path, "telephone": r["phone"], "serviceType": svc, "description": desc,
             "address": {"@type": "PostalAddress", "addressLocality": loc, "addressRegion": "Odisha",
                         "postalCode": r["pincode"], "addressCountry": "IN"},
             "areaServed": [{"@type": "PostalAddress", "postalCode": r["pincode"], "addressLocality": "Bhubaneswar"},
                            {"@type": "City", "name": "Bhubaneswar"}],
             "priceRange": r["price_range"]},
            {"@type": "FAQPage", "dateModified": TODAY_ISO, "mainEntity": faq}]
        inner = (f'<div class="w"><nav class="bc"><a href="/">Home</a> › <a href="/area/{slugify(loc)}/">{esc(loc)}</a> › {esc(svc)}</nav>'
                 f'<h1>{esc(svc)} in {esc(loc)}, Bhubaneswar – Cost &amp; Clinic Guide</h1>'
                 f'<span class="badge">Updated: {TODAY_NICE}</span><span class="badge">{esc(SEASON)}</span>'
                 f'<div class="ans"><strong>Quick answer:</strong> {esc(answer)}</div>'
                 f'{sponsor_card(loc)}'
                 f'<div class="card"><h2>Fee estimate</h2><div><span class="old">{inr(hi) if hi else ""}</span> '
                 f'<span class="big">{esc(r["price_range"])}</span></div>'
                 f'<p>Pincode {esc(r["pincode"])} · Near {esc(r["landmark"])} · Appointment: {esc(r["turnaround"])}</p>'
                 f'<p><small>Struck-through figure = high end of the typical range.</small></p></div>'
                 f'<div class="card"><h2>🔥 Build your appointment request</h2>'
                 f'<label>Step 1 – Treatment tier</label><select id="tier"><option>Basic</option><option selected>Standard</option><option>Advanced</option></select>'
                 f'<label>Step 2 – Preferred slot</label><select id="slot"><option>Morning</option><option>Afternoon</option><option>Evening</option></select>'
                 f'<p>Estimated fee: <span class="big" id="fee-out"></span></p>'
                 f'<a class="btn wa-link" href="https://wa.me/">💬 Send request on WhatsApp</a></div>'
                 f'{coupon_html}'
                 f'<div class="card"><h2>Clinic fee transparency</h2><table><tr><th>Tier</th><th>Estimate</th></tr>'
                 f'<tr><td>Basic</td><td>{inr(lo) if lo else "Ask clinic"}</td></tr>'
                 f'<tr><td>Standard</td><td>{inr(mid) if mid else "Ask clinic"}</td></tr>'
                 f'<tr><td>Advanced</td><td>{inr(hi) if hi else "Ask clinic"}</td></tr></table>'
                 f'<p><small>{esc(tip)}</small></p></div>'
                 f'<div class="card"><h2>3 things to check before you book</h2><ul class="l">'
                 f'<li>✔ Are instruments sterilised / disposable items used for each patient?</li>'
                 f'<li>✔ Is the clinician\'s registration (Dental Council / Medical Council) displayed?</li>'
                 f'<li>✔ Is the full fee given in writing before treatment?</li></ul></div>'
                 f'<div class="card"><h2>{esc(r["faq_q"])}</h2><p>{esc(r["faq_a"])}</p></div>'
                 f'<h2>Related in Bhubaneswar</h2><ul class="l">{mesh}</ul>'
                 f'<p><a href="/area/{slugify(loc)}/">All treatments in {esc(loc)}</a> · <a href="/pincode/{esc(r["pincode"])}/">Pincode {esc(r["pincode"])}</a></p></div>'
                 f'<script type="application/json" id="fee-data">{jd(tiers)}</script>')
        attrs = (f'data-slug="{esc(slug)}" data-locality="{esc(loc)}" data-service="{esc(svc)}" data-pincode="{esc(r["pincode"])}" '
                 f'data-landmark="{esc(r["landmark"])}" data-default-wa="{esc(digits(r["whatsapp"]))}" data-default-phone="{esc(digits(r["phone"]))}"')
        write(f"{slug}/index.html", page(title, desc, path, inner, graph, attrs, PAGE_JS))

    # ---------- hubs ----------
    def hub(kind, key, items, path, label):
        urls.append(path)
        lis = "".join(f'<li><a href="/{x["slug"]}/">{esc(x["service"])} in {esc(x["locality"])} ({esc(x["pincode"])})</a></li>' for x in items)
        title = f"{label} – Dental, Skin & Hair Clinic Costs, Bhubaneswar"
        desc = f"Compare dental, root canal, braces, skin and hair treatment costs for {label} in Bhubaneswar, Odisha."
        graph = [crumbs([("Home", "/"), (label, path)]),
                 {"@type": "CollectionPage", "name": title, "url": DOMAIN + path, "dateModified": TODAY_ISO}]
        inner = (f'<div class="w"><nav class="bc"><a href="/">Home</a> › {esc(label)}</nav><h1>{esc(label)} – Treatment Cost Guide</h1>'
                 f'<span class="badge">Updated: {TODAY_NICE}</span>{sponsor_card(label)}<ul class="l">{lis}</ul></div>')
        attrs = f'data-slug="{esc(kind)}-{esc(slugify(key))}" data-locality="{esc(key)}" data-service="" data-pincode="{esc(loc_pin.get(key, key if kind=="pincode" else ""))}" data-landmark="" data-default-wa="{EMPIRE_WHATSAPP}" data-default-phone="{EMPIRE_WHATSAPP}"'
        write(path.strip("/") + "/index.html", page(title, desc, path, inner, graph, attrs, SIMPLE_JS))

    for loc, items in sorted(by_loc.items()):
        hub("area", loc, items, f"/area/{slugify(loc)}/", f"{loc}, Bhubaneswar")
    for pin, items in sorted(by_pin.items()):
        hub("pincode", pin, items, f"/pincode/{pin}/", f"Pincode {pin}")

    # ---------- homepage ----------
    areas = "".join(f'<a href="/area/{slugify(l)}/">{esc(l)}</a>' for l in sorted(by_loc))
    pins = "".join(f'<a href="/pincode/{esc(p)}/">{esc(p)}</a>' for p in sorted(by_pin))
    svcs = ", ".join(esc(s) for s in sorted(by_srv))
    inner = (f'<div class="w"><h1>{esc(SITE_NAME)}</h1><span class="badge">Updated: {TODAY_NICE}</span>'
             f'<div class="ans">Compare dental, root canal, braces, skin and hair treatment costs across Bhubaneswar localities and pincodes. Treatments covered: {svcs}.</div>'
             f'{sponsor_card("Bhubaneswar")}<h2>Browse by locality</h2><div class="grid">{areas}</div>'
             f'<h2>Browse by pincode</h2><div class="grid">{pins}</div></div>')
    graph = [crumbs([("Home", "/")]),
             {"@type": "WebSite", "name": SITE_NAME, "url": DOMAIN + "/"}]
    attrs = f'data-slug="home" data-locality="Bhubaneswar" data-service="" data-pincode="" data-landmark="" data-default-wa="{EMPIRE_WHATSAPP}" data-default-phone="{EMPIRE_WHATSAPP}"'
    write("index.html", page(SITE_NAME, "Verified dental, skin & hair clinic treatment cost index for Bhubaneswar, Odisha.", "/", inner, graph, attrs, SIMPLE_JS))

    # ---------- sitemaps / robots / headers / indexnow ----------
    chunks = [urls[i:i + CHUNK] for i in range(0, len(urls), CHUNK)]
    idx = ['<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for n, ch in enumerate(chunks, 1):
        body = "".join(f"<url><loc>{DOMAIN}{u}</loc><lastmod>{TODAY_ISO}</lastmod></url>" for u in ch)
        write(f"sitemap-{n}.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>')
        idx.append(f"<sitemap><loc>{DOMAIN}/sitemap-{n}.xml</loc><lastmod>{TODAY_ISO}</lastmod></sitemap>")
    idx.append("</sitemapindex>")
    write("sitemap-index.xml", "".join(idx))
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap-index.xml\n")
    write("_headers", "/*\n  X-Robots-Tag: index, follow\n  Cache-Control: public, max-age=3600\n  X-Content-Type-Options: nosniff\n")
    write(f"{INDEXNOW_KEY}.txt", INDEXNOW_KEY)

    try:
        payload = json.dumps({"host": DOMAIN.replace("https://", ""), "key": INDEXNOW_KEY,
                              "keyLocation": f"{DOMAIN}/{INDEXNOW_KEY}.txt",
                              "urlList": [DOMAIN + u for u in urls[:10000]]}).encode()
        req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload,
                                     headers={"Content-Type": "application/json; charset=utf-8"}, method="POST")
        print("IndexNow status:", urllib.request.urlopen(req, timeout=8).status)
    except Exception as e:
        print("IndexNow ping skipped (non-blocking):", e)
    print(f"Built {len(rows)} service pages, {len(by_loc)} area hubs, {len(by_pin)} pincode hubs, {len(urls)} URLs total.")

if __name__ == "__main__":
    main()
