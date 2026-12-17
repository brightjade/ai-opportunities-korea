"""data/programs.jsonl을 읽고 쓰고 검사한다."""
import datetime as dt
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = ROOT / "data/programs.jsonl"
LEADS = ROOT / "data/leads.jsonl"
WATCH = ROOT / "state/watch.json"
QUEUE = ROOT / "state/queue.json"
TOLD = ROOT / "state/told.json"

KST = dt.timezone(dt.timedelta(hours=9))
# 받는 금액을 크기순으로 세우려고 쓰는 어림 환율(원, 2026-12-17 기준)
KRW = {"KRW": 1, "USD": 1354, "EUR": 1448, "GBP": 1728, "CHF": 1552, "CAD": 936, "SGD": 1039, "HKD": 173, "CNY": 202, "JPY": 8.35, "AUD": 866}
ENUM = {
    "kind": ("credits", "compute", "software", "grant", "fellowship", "award", "early-career", "travel", "school", "competition", "service"),
    "korea": ("yes", "no", "unclear"),
    "submitter": ("self", "advisor", "department", "institution", "other"),
    "status": ("open", "rolling", "upcoming", "closed-recurs", "paused", "ended", "unknown"),
    "deadline_kind": ("official", "list", "estimate", "none"),
    "cadence": ("yearly", "twice-yearly", "quarterly", "monthly", "biennial", "rolling", "once", "unknown"),
    "effort": ("low", "medium", "high"),
    "source": ("official", "list", "secondary", "search-only"),
    "grade": ("a", "b", ""),
}
FIELDS = ("nlp", "vision", "speech", "robotics", "systems", "security", "software", "hci", "science", "safety")
WHO = ("undergrad", "masters", "phd", "postdoc", "faculty", "lab", "anyone")
DEFAULTS = {
    "id": "", "name": "", "org": "", "kind": "", "gives": "", "worth": "", "who": [], "who_note": "", "korea": "unclear",
    "submitter": "other", "status": "unknown", "deadline": None, "deadline_kind": "none", "opens": "", "cadence": "unknown",
    "typical_months": [], "last_cycle": "", "effort": "medium", "note": "", "link": "", "source": "secondary", "recheck": False,
    "checked": "", "grade": "", "fields": [], "domestic": False, "refs": {},
}
WORTH = re.compile(rf"({'|'.join(KRW)}) (\d+)")
DEADLINE = re.compile(r"\d{4}-\d\d-\d\d(T\d\d:\d\d(:\d\d)?([+-]\d\d:\d\d|Z))?")


def today():
    return dt.datetime.now(KST).date()


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def write_jsonl(path, rows, key="id"):
    path.parent.mkdir(exist_ok=True)
    rows = sorted(rows, key=lambda r: r[key])
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def write_json(path, value):
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=0, sort_keys=True) + "\n", encoding="utf-8")


def load():
    return read_jsonl(PROGRAMS)


def save(rows):
    write_jsonl(PROGRAMS, [{k: r[k] for k in DEFAULTS} for r in rows])


def ends_at(deadline):
    """마감을 시각으로 바꾼다. 시각이 없는 날짜는 한국시간으로 그날 끝까지다."""
    if not deadline:
        return None
    at = dt.datetime.fromisoformat(deadline.replace("Z", "+00:00"))
    return at if at.tzinfo else dt.datetime.combine(at.date(), dt.time(23, 59, 59), KST)


def is_past(deadline, now=None):
    at = ends_at(deadline)
    return bool(at) and at < (now or dt.datetime.now(KST))


def to_krw(worth):
    if not worth:
        return None
    currency, amount = WORTH.fullmatch(worth).groups()
    return round(int(amount) * KRW[currency])


def problems(rows):
    out, seen = [], set()
    for r in rows:
        where = r.get("id") or "(id 없음)"
        if set(r) != set(DEFAULTS):
            out.append(f"{where}: 칸이 다름 {sorted(set(r) ^ set(DEFAULTS))}")
            continue
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", r["id"]) or r["id"] in seen:
            out.append(f"{where}: id 꼴이 틀렸거나 겹침")
        seen.add(r["id"])
        out += [f"{where}: {k}={r[k]!r}" for k, ok in ENUM.items() if r[k] not in ok]
        out += [f"{where}: {k}가 비었음" for k in ("name", "org", "gives", "who", "checked") if not r[k]]
        if not set(r["who"]) <= set(WHO):
            out.append(f"{where}: who={r['who']}")
        if not set(r["fields"]) <= set(FIELDS):
            out.append(f"{where}: fields={r['fields']}")
        if not all(isinstance(m, int) and 1 <= m <= 12 for m in r["typical_months"]):
            out.append(f"{where}: typical_months={r['typical_months']}")
        if r["deadline"] and not DEADLINE.fullmatch(r["deadline"]):
            out.append(f"{where}: deadline={r['deadline']!r}")
        if r["worth"] and not WORTH.fullmatch(r["worth"]):
            out.append(f"{where}: worth={r['worth']!r}")
        if r["link"] and not r["link"].startswith(("https://", "http://")):
            out.append(f"{where}: link={r['link']!r}")
    return out
