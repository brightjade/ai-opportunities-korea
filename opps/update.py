"""토큰 없이 도는 갱신: 지난 마감 넘기기, 다른 목록과 맞추기, 페이지 변화 찾기. 사람이 볼 것만 줄에 세운다."""
import re
from urllib.parse import urlsplit

from . import data, sources, watch

DULL = set("the of for and in to a an on at by with program programme programs fellowship fellowships grant grants award awards "
           "research ai fund funding credits credit phd postdoctoral call calls foundation institute school summer winter international annual "
           "challenge challenges contest competition hackathon korea 2025 2026 2027 2028".split())
DULL_KR = re.compile(r"20\d\d\s?년?도?|제?\s?\d+\s?(?:기|회|차|학기|월)|학년도|신규|지원대상|과제|공모전|공모|공고|모집|선발|선정|신청|접수|안내|추천|사업|지원|참여자|프로그램|장학생|장학금|통합|연구자|및|[^가-힣a-zA-Z]")


# 여러 곳의 글이 모이는 게시판이라, 같은 주소라고 같은 프로그램은 아니다
BOARDS = ("docs.google.com", "github.com", "forms.gle", "discuss.pytorch.kr", "linkareer.com", "www.all-con.co.kr", "all-con.co.kr", "cse.snu.ac.kr", "dacon.io", "daker.ai",
          "conf.researchr.org", "eiec.kdi.re.kr", "syu.ac.kr", "kaggle.com")
NOTICES = ("iris", "nipa", "snu", "pytorchkr", "contest")  # 공고 한 건이 한 줄이라 프로그램과 이어 두지 않는다


def words(name):
    return {w for w in re.findall(r"[a-z0-9]{2,}", name.lower()) if w not in DULL}


def pairs(name):
    s = re.sub(r"[a-z]+", lambda m: "" if m[0] in DULL else m[0], name.lower())
    s = DULL_KR.sub("", s)
    return {s[i:i + 2] for i in range(len(s) - 1)} if len(re.findall("[가-힣]", s)) >= 2 else set()


def place(url):
    p = urlsplit(url or "")
    # 게시판은 글 번호가 물음표 뒤에 있으니 남기고, 광고용 꼬리표만 뗀다
    query = "&".join(sorted(q for q in p.query.split("&") if q and not re.match(r"utm_|ref=|page=", q)))
    path = re.sub(r"/(?:en|index\.html?)$", "", p.path.rstrip("/").lower())
    return re.sub(r"^www\.", "", p.netloc.lower()), path + ("?" + query if query else "")


def likeness(name, url, other_name, other_url):
    """0이면 다른 것, 클수록 같은 프로그램일 가능성이 크다."""
    here, there = place(url), place(other_url)
    a, b = words(name), words(other_name)
    common, every = a & b, a | b
    score = len(common) / len(every) if every else 0
    same_host = here[0] == there[0] != "" and here[0] not in BOARDS
    if here == there and len(here[1]) > 1:
        return 2 + score
    if same_host and (score >= .34 or a and a <= b or b and b <= a):
        return 1 + score
    if score >= .6 and len(common) >= 2 or score == 1 and max(map(len, common)) >= 6:
        return score
    ka, kb = pairs(name), pairs(other_name)
    if ka and kb:
        score = len(ka & kb) / min(len(ka), len(kb))
        if score >= .8 and min(len(ka), len(kb)) >= 4:
            return score
    return 0


def match(thing, rows):
    for r in rows:
        if r["refs"].get(thing["src"]) == thing["key"].split(":", 1)[1]:
            return r
    best = max(rows, key=lambda r: likeness(r["name"], r["link"], thing["name"], thing["url"]), default=None)
    return best if best and likeness(best["name"], best["link"], thing["name"], thing["url"]) else None


def roll(rows, queue):
    """마감이 지난 것을 다음 회차로 넘긴다."""
    log = []
    for r in rows:
        if not data.is_past(r["deadline"]):
            continue
        day = data.ends_at(r["deadline"]).astimezone(data.KST).date()
        if r["status"] == "rolling":
            tell(queue, r["id"], f"상시 접수인데 적힌 마감 {day}가 지났음")
        elif r["cadence"] == "once":
            r["status"] = "ended"
        else:
            r["status"] = "closed-recurs" if r["cadence"] != "unknown" or r["typical_months"] else "unknown"
            r["typical_months"] = sorted(set(r["typical_months"]) | {day.month}) if not r["typical_months"] else r["typical_months"]
        r["last_cycle"] = f"{day.year}: ~{day.month}/{day.day}" + (f" · {r['last_cycle']}" if r["last_cycle"] and str(day.year) not in r["last_cycle"] else "")
        r["deadline"], r["deadline_kind"], r["recheck"] = None, "none", False
        log.append(f"{r['id']}: {day} 마감 지남 → {r['status']}")
    return log


def tell(queue, key, message):
    if message not in queue.setdefault(key, []):
        queue[key].append(message)


def sync(rows, leads, queue, told):
    """다른 목록을 읽어 마감을 채우고, 어긋나는 것은 알리고, 없는 것은 후보로 올린다."""
    log, known = [], {x["key"] for x in leads}

    def once(r, thing, message):
        mark = f"{r['id']}|{thing['src']}"
        if told.get(mark) != message:
            told[mark] = message
            tell(queue, r["id"], message)

    for src, read in sources.ALL.items():
        try:
            things = read()
        except Exception as e:  # 한 곳이 막혀도 나머지는 계속한다
            log.append(f"{src}: 못 읽음 ({type(e).__name__}: {e})")
            continue
        fresh = 0
        for t in things:
            r = match(t, rows)
            if r is None:
                if not t["abroad"] and t["key"] not in known and not (data.is_past(t["deadline"]) and src in ("nipa", "aisafety", "arf", "contest")):
                    leads.append({**{k: t[k] for k in ("key", "name", "org", "url", "about", "deadline")}, "found": data.today().isoformat(), "state": "new", "why": ""})
                    known.add(t["key"])
                    fresh += 1
                continue
            if src in NOTICES:
                if t["open"] is not False and not (r["status"] == "open" and r["deadline"]):
                    once(r, t, f"국내 공고 올라옴: {t['name']} {t['url']}" + (f" (~{t['deadline']})" if t["deadline"] else ""))
                continue
            number = t["key"].split(":", 1)[1]
            if r["refs"].setdefault(src, number) != number:
                continue
            name = sources.CREDITS[src][0]
            if data.is_past(t["deadline"]):
                t["open"] = False if t["open"] is None else t["open"] and None
            if t["deadline"] and not data.is_past(t["deadline"]) and t["open"] is not False:
                if not r["deadline"]:
                    if r["status"] != "rolling":
                        r.update(deadline=t["deadline"], deadline_kind="list", recheck=True, status="open" if t["open"] else "upcoming")
                        log.append(f"{r['id']}: 마감 {t['deadline']} ({name})")
                    else:
                        once(r, t, f"{name}에는 마감 {t['deadline']}")
                elif abs((data.ends_at(r["deadline"]).date() - data.ends_at(t["deadline"]).date()).days) > 1:
                    once(r, t, f"마감이 다름: 우리 {r['deadline'][:10]}, {name} {t['deadline']}")
            elif t["seen"] <= r["checked"]:
                continue  # 우리가 더 나중에 확인했으면 열림·닫힘은 우리 것을 믿는다
            elif t["open"] is False and r["status"] in ("open", "rolling") and not (r["deadline"] and r["deadline_kind"] == "official"):
                once(r, t, f"{name}에는 닫힘")
            elif t["open"] and r["status"] not in ("open", "rolling"):
                once(r, t, f"{name}에는 열림. 우리는 {r['status']}")
        log.append(f"{src}: {len(things)}건 읽음, 새 후보 {fresh}건")
    return log


def run(steps=("roll", "sync", "watch")):
    rows, leads = data.load(), data.read_jsonl(data.LEADS)
    queue, told = data.read_json(data.QUEUE), data.read_json(data.TOLD)
    log = []
    if "roll" in steps:
        log += roll(rows, queue)
    if "sync" in steps:
        log += sync(rows, leads, queue, told)
    data.save(rows)
    data.write_jsonl(data.LEADS, leads, "key")
    if "watch" in steps:
        changes = watch.run(rows)
        for key, found in changes.items():
            for message in found:
                tell(queue, key, message)
        log.append(f"페이지 변화 {len(changes)}건")
    data.write_json(data.QUEUE, {k: v for k, v in queue.items() if v})
    data.write_json(data.TOLD, told)
    return log
