"""학회 누리집에서 여비·자원봉사·박사 컨소시엄·학생 대회 안내를 찾는다. 회차마다 주소가 바뀌어 watch로는 못 잡는 것을 메운다.

목록은 data/venues.txt에 한 줄에 하나씩 `분야 | 학회 | 주소`로 적는다. 주소의 {yyyy}와 {yy}는 올해와 다음 해로 바꿔 본다.
"""
import html
import re
from urllib.parse import urljoin

from . import data, watch, web

VENUES = data.ROOT / "data/venues.txt"
WANT = re.compile(r"travel.{0,12}(?:grant|award|support|fund)|financ.{0,12}(?:aid|assist|support)|student.{0,12}(?:grant|support|volunteer|travel|research.comp|stipend)"
                  r"|volunteer|doctoral|ph\.?d.?.{0,3}(?:forum|symp|colloq|school)|conferenceship|scholarship|mentor|diversity.{0,12}(?:grant|support)"
                  r"|stipend|registration.waiver|dissertation|summer.school|young.professional|early.career", re.I)
SKIP = re.compile(r"\.(?:pdf|png|jpe?g|zip|docx?)$|twitter|facebook|linkedin|login|committee|organiz|chairs?\b|visa|mailto|judges", re.I)
FACT = re.compile(r"\$|€|£|eligib|appl(?:y|ic)|deadline|submit|waive|award|reimburs", re.I)


def addresses(field=None):
    year, out = data.today().year, []
    for line in VENUES.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        area, name, url = (x.strip() for x in line.split("|"))
        if field and area != field:
            continue
        years = (year + 1, year) if "{" in url else (year,)
        out += [(name, url.replace("{yyyy}", str(y)).replace("{yy}", str(y % 100))) for y in years]
    return out


def links(url, page):
    out = {}
    for href, label in re.findall(r"""(?is)<a\b[^>]*?href=["']([^"'#]+)[^>]*>(.*?)</a>""", page):
        label, target = web.text_of(label), urljoin(url, html.unescape(href))
        if target.startswith("http") and (WANT.search(label) or WANT.search(href)) and not SKIP.search(f"{target} {label}"):
            out.setdefault(target, label[:50])
    return out


def gist(page):
    """메뉴를 빼고 자격·마감·금액이 가장 몰린 곳을 짧게 준다."""
    text = web.text_of(re.sub(r"(?is)<(nav|header|footer)\b.*?</\1>", " ", page))
    at = [m.start() for m in FACT.finditer(text)]
    best = max(at, key=lambda i: sum(i <= j < i + 260 for j in at), default=0)
    return list(watch.signals(text, data.today()))[:4], text[max(0, best - 30):best + 250]


def run(field=None, urls=()):
    """이미 목록에 있는 주소는 빼고 보여 준다."""
    known = {r["link"].rstrip("/") for r in data.load()}
    places = [(u, u) for u in urls] or addresses(field)
    homes = web.fetch_all([u for _, u in places])
    found = {u: {t: label for t, label in links(homes[u][1], homes[u][2]).items() if t.rstrip("/") not in known} for _, u in places}
    pages = web.fetch_all([t for part in found.values() for t in list(part)[:8]])
    out = []
    for name, u in places:
        status = homes[u][0]
        new = [(t, label) for t, label in list(found[u].items())[:8] if pages[t][0] == 200]
        if status != 200 or not new:
            out.append(f"{name} [{status}] 새로 볼 것 없음 {u}")
            continue
        out.append(f"\n## {name} {u}")
        for t, label in new:
            dates, text = gist(pages[t][2])
            out.append(f"- {label} | {t} | {' '.join(dates)}\n  {text}")
    return "\n".join(out)
