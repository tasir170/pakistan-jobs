#!/usr/bin/env python3
"""Daily 7 AM PKT refresh: prune jobs expired >7 days, stamp data.json.
New-job discovery: queries DuckDuckGo HTML for each source and adds
unseen result links as 'check advertisement' entries ONLY when a future
last-date can be parsed from the snippet; otherwise nothing is invented.
"""
import json, re, sys, urllib.parse, urllib.request, datetime, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"
QUERIES = [
 "ETEA jobs last date apply", "NTS jobs Pakistan last date", "OTS jobs last date",
 "KPPSC jobs last date", "FPSC jobs last date", "National Job Portal NJP jobs",
 "bank jobs Pakistan last date apply", "joinpakarmy jobs", "joinpaf jobs",
 "ASF jobs last date", "Frontier Constabulary jobs", "Islamabad Police jobs",
 "Jang newspaper jobs today Pakistan", "Aaj newspaper jobs KPK",
 "Express newspaper jobs Pakistan", "Dawn newspaper jobs Pakistan",
 "Mashriq newspaper jobs Peshawar", "private jobs KPK Peshawar Mardan",
]
MONTHS = {m:i+1 for i,m in enumerate(
 ["january","february","march","april","may","june","july","august",
  "september","october","november","december"])}
def parse_date(text, today):
    t = text.lower()
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\s*,?\s+(20\d{2})", t)
    if m:
        mon = [k for k in MONTHS if k.startswith(m.group(2)[:3])][0]
        try: d = datetime.date(int(m.group(3)), MONTHS[mon], int(m.group(1)))
        except ValueError: return None
        return d if d >= today else None
    m = re.search(r"(january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d{2})", t)
    if m:
        mon = [k for k in MONTHS if k.startswith(m.group(1)[:3])][0]
        try: d = datetime.date(int(m.group(3)), MONTHS[mon], int(m.group(2)))
        except ValueError: return None
        return d if d >= today else None
    m = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/](20\d{2})\b", t)
    if m:
        try: d = datetime.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError: return None
        return d if d >= today else None
    return None
def search(q):
    url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(q)
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8","ignore")
    out=[]
    for m in re.finditer(r'class="result__a" href="([^"]+)"[^>]*>(.*?)</a>.*?class="result__snippet"[^>]*>(.*?)</a>', html, re.S):
        link, title, snip = m.groups()
        clean = lambda s: re.sub(r"<[^>]+>","",s).strip()
        out.append((urllib.parse.unquote(link), clean(title), clean(snip)))
    return out
def main():
    data = json.loads(DATA.read_text())
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5))).date()
    jobs = [j for j in data["jobs"] if not j.get("lastDate") or
            (today - datetime.date.fromisoformat(j["lastDate"])).days <= 7]
    seen = {(j.get("title","").lower(), j.get("sourceUrl","")) for j in jobs}
    added = 0
    for q in QUERIES:
        try: results = search(q)
        except Exception as e:
            print("search failed", q, e); continue
        for link, title, snip in results[:5]:
            d = parse_date(snip + " " + title, today)
            if not d or (title.lower(), link) in seen: continue
            jobs.append({"id": max([j.get("id",0) for j in jobs], default=0)+1,
              "title": title, "organization": None, "category": "Other",
              "newspaper": None, "city": None, "province": None, "domicile": None,
              "qualification": None, "ageLimit": None, "bps": None,
              "seatsTotal": None, "seatsMale": None, "seatsFemale": None,
              "seatsNote": None, "lastDate": d.isoformat(),
              "applyProcedure": "Official advertisement link par details check karke apply karein.",
              "applyUrl": None, "sourceName": urllib.parse.urlparse(link).netloc,
              "sourceUrl": link, "summary": snip,
              "urduSummary": "تفصیلات اور درخواست کا طریقہ اشتہار کے لنک پر دیکھیں۔ آخری تاریخ: " + d.isoformat(),
              "testDate": None, "rollSlip": None, "resultInfo": None, "profession": None})
            seen.add((title.lower(), link)); added += 1
    data["jobs"] = sorted(jobs, key=lambda j: j.get("lastDate") or "9999")
    data["generatedAt"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    data["todayKarachi"] = today.isoformat()
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(f"jobs={len(jobs)} added={added} date={today}")
if __name__ == "__main__": main()
