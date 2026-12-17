"""프로그램 페이지에서 마감과 접수 상태에 관한 문구만 뽑아 두고, 지난번과 달라졌는지 본다."""
import re
from urllib.parse import urlsplit

from . import data, web

MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
M = r"(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?"
DATES = [
    (re.compile(r"\b(20\d\d)[-./]\s?(\d{1,2})[-./]\s?(\d{1,2})\b"), "ymd"),
    (re.compile(r"(20\d\d)\s?년\s?(\d{1,2})\s?월\s?(\d{1,2})\s?일"), "ymd"),
    (re.compile(rf"\b{M}\s+(\d{{1,2}})(?:st|nd|rd|th)?,?\s+(20\d\d)\b", re.I), "Mdy"),
    (re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+{M},?\s+(20\d\d)\b", re.I), "dMy"),
    (re.compile(rf"\b{M}\s+(\d{{1,2}})(?:st|nd|rd|th)?\b(?!,?\s+20\d\d)", re.I), "Md"),
    (re.compile(r"(?<![\d년])(\d{1,2})\s?월\s?(\d{1,2})\s?일"), "md"),
]
NEAR = re.compile(r"deadline|\bdue\b|appl(?:y|ication)|submi|clos(?:e|ing)|open(?:s|ing)?\b|nominat|registration|마감|접수|신청|모집|공모|제출|기한|기간", re.I)
STATES = [
    ("closed", r"(?:applications?|submissions?|nominations?|call|program(?:me)?|registration)\s+(?:is|are|has|have|now|currently)?\s*(?:now |currently |been )*closed|no longer accepting|not (?:currently )?accepting|deadline has passed|접수\s?마감|모집\s?마감|모집이 종료|접수가 종료"),
    ("open", r"(?:applications?|submissions?|nominations?|registration)\s+(?:is|are)\s+(?:now |currently )*open|now (?:open|accepting)|apply now|접수\s?중|모집\s?중"),
    ("rolling", r"rolling basis|year-round|수시\s?접수|상시\s?(?:접수|모집)"),
    ("ended", r"discontinued|has been retired|no longer (?:offered|available)|program(?:me)? has ended|서비스\s?종료"),
]
STATES = [(name, re.compile(pattern, re.I)) for name, pattern in STATES]
AROUND = 110


# 다른 대회 날짜가 옆에 같이 뜨거나 접속한 나라에 따라 다른 글이 오는 곳. 늘 바뀐 것처럼 보여서 보지 않는다
NOISY = ("linkareer.com", "all-con.co.kr", "thinkyou.co.kr", "wevity.com", "discuss.pytorch.kr", "studyinkorea.go.kr")


def day(kind, groups):
    month = lambda name: MONTHS.index(name[:3].lower()) + 1
    y, m, d = {"ymd": lambda a, b, c: (int(a), int(b), int(c)), "Mdy": lambda a, b, c: (int(c), month(a), int(b)),
               "dMy": lambda a, b, c: (int(c), month(b), int(a)), "Md": lambda a, b: (None, month(a), int(b)),
               "md": lambda a, b: (None, int(a), int(b))}[kind](*groups)
    if not (1 <= m <= 12 and 1 <= d <= 31):
        return None
    return f"{y}-{m:02d}-{d:02d}" if y else f"{m:02d}-{d:02d}"


def signals(text, today):
    """{"2027-01-15": "…그 둘레 글…", "open": "…"} 꼴. 지난 날짜와 마감과 무관한 날짜는 뺀다."""
    out = {}
    for pattern, kind in DATES:
        for m in pattern.finditer(text):
            near = text[max(0, m.start() - AROUND):m.end() + AROUND]
            when = day(kind, m.groups())
            if not when or not NEAR.search(near) or len(when) == 10 and when < today.isoformat():
                continue
            out.setdefault(when, near.strip())
    for name, pattern in STATES:
        m = pattern.search(text)
        if m:
            out[name] = text[max(0, m.start() - 60):m.end() + 60].strip()
    full = {w[5:] for w in out if len(w) == 10}
    return {w: near for w, near in out.items() if w not in full}


def reach(status, text):
    if status == -1:
        return "robots"
    if status in (404, 410):
        return "gone"
    if status != 200:
        return "blocked"
    return "ok" if len(text) >= 400 else "empty"


def compare(old, new, today):
    """사람이 봐야 할 변화만 문장으로 준다. 없으면 빈 목록."""
    if not old:
        return ["페이지가 없어짐"] if new["reach"] == "gone" else []
    if new["reach"] == "gone":
        return [] if old["reach"] == "gone" else ["페이지가 없어짐"]
    if new["reach"] != "ok" or old["reach"] != "ok":
        return []
    out = [f"새 문구 [{w}] …{near}…" for w, near in new["signals"].items() if w not in old["signals"]]
    # 지난 날짜가 사라지는 것은 당연하니, 아직 안 지난 날짜가 없어질 때만 알린다
    out += [f"사라진 날짜 [{w}]" for w in old["signals"] if len(w) == 10 and w >= today.isoformat() and w not in new["signals"]]
    return out


def look(url):
    """한 페이지를 지금 열어 마감과 상태 문구를 준다."""
    status, _, page = web.fetch_all([url])[url]
    text = web.text_of(page)
    return reach(status, text), signals(text, data.today())


def run(rows):
    """모든 프로그램 페이지를 받아 지문을 새로 쓰고, {id: [변화]}를 준다."""
    today = data.today()
    state = data.read_json(data.WATCH)
    rows = [r for r in rows if r["link"] and r["status"] != "ended" and not urlsplit(r["link"]).netloc.endswith(NOISY)]
    pages = web.fetch_all([r["link"] for r in rows])
    changes = {}
    for r in rows:
        status, final, page = pages[r["link"]]
        text = web.text_of(page) if not page.lstrip().startswith(("{", "[")) else page
        new = {"link": r["link"], "http": status, "reach": reach(status, text), "seen": today.isoformat(), "signals": signals(text, today)}
        old = state.get(r["id"])
        if old and old["link"] != r["link"]:
            old = None
        found = compare(old, new, today)
        if found:
            changes[r["id"]] = found
        # 잠깐 안 열린 것이면 지난번에 읽은 지문을 지우지 않는다
        if old and old["reach"] == "ok" and new["reach"] in ("blocked", "empty"):
            new = {**old, "missed": old.get("missed", 0) + 1}
        state[r["id"]] = {**new, "signals": sorted(new["signals"])}  # 남의 글은 남기지 않고 날짜와 상태 이름만 둔다
    keep = {r["id"] for r in data.load()}
    data.write_json(data.WATCH, {k: v for k, v in state.items() if k in keep})
    return changes
