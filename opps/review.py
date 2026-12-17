"""스크립트가 줄 세워 둔 것을 짧게 보여 주고, 판단한 결과를 데이터에 적는다."""
import json

from . import data, sources, update

SOON = 45      # 이 날수 안에 다음 회차 달이 오면 "때가 됨"
STALE = 30     # 이 날수보다 오래 안 본 것만 다시 본다


def due(rows):
    """스크립트가 못 읽는 페이지 가운데 다음 회차가 가까운 것. 읽히는 페이지는 바뀌면 저절로 알게 된다."""
    today, state = data.today(), data.read_json(data.WATCH)
    out = {}
    for r in rows:
        if r["status"] not in ("closed-recurs", "upcoming") or r["deadline"] or state.get(r["id"], {}).get("reach") == "ok":
            continue
        ahead = [(m - today.month) % 12 * 30 for m in r["typical_months"]]
        if ahead and min(ahead) <= SOON and (today - data.dt.date.fromisoformat(r["checked"])).days > STALE:
            out[r["id"]] = [f"때가 됨({'·'.join(map(str, r['typical_months']))}월). 스크립트가 못 읽는 페이지라 직접 열어 봐야 함"]
    return out


def line(r):
    months = "·".join(map(str, r["typical_months"]))
    return (f"{r['id']} [{r['grade'] or '-'}] {r['name']} | {r['status']} | 마감 {r['deadline'] or '-'} | 여는 달 {months or '-'}"
            f" | {r['source']} {r['checked']} | {r['link']}")


def show(limit=40, everything=False):
    rows = {r["id"]: r for r in data.load()}
    waiting = due(rows.values())
    for key, found in data.read_json(data.QUEUE).items():
        if key in rows:
            waiting[key] = found + waiting.get(key, [])
    order = sorted(waiting, key=lambda k: ("ab".find(rows[k]["grade"]) % 3 if rows[k]["grade"] else 3, k))
    out = [f"# 확인할 프로그램 {len(order)}건"]
    for key in order if everything else order[:limit]:
        out += [line(rows[key])] + [f"  - {m[:330]}" for m in waiting[key][:5]] + ([f"  - 그 밖에 {len(waiting[key]) - 5}건"] if len(waiting[key]) > 5 else [])
    leads = [x for x in data.read_jsonl(data.LEADS) if x["state"] == "new"]
    out.append(f"\n# 새 후보 {len(leads)}건")
    for x in leads if everything else leads[:limit]:
        out.append(f"{x['key']} | {x['name']} | {x['org']} | {x['about'][:150]} | {x['deadline'] or '-'} | {x['url']}")
    return "\n".join(out)


def clear(ids):
    queue = data.read_json(data.QUEUE)
    data.write_json(data.QUEUE, {k: v for k, v in queue.items() if k not in ids})


def put(key, changes):
    """한 건을 고친다. 확인한 날과 '재확인' 표시도 함께 갱신한다."""
    rows = data.load()
    r = next((r for r in rows if r["id"] == key), None)
    if r is None:
        raise SystemExit(f"{key}: 없는 id")
    r.update({"checked": data.today().isoformat(), "recheck": False, **changes})
    keep(rows)
    clear([key])
    return line(r)


def done(ids):
    rows = data.load()
    for r in rows:
        if r["id"] in ids:
            r["checked"] = data.today().isoformat()
    keep(rows)
    clear(ids)


def add(new):
    """새 프로그램을 더한다. 빈 칸은 기본값으로 채우고, lead에 후보 열쇠를 적으면 그 후보를 처리한 것으로 바꾼다."""
    rows, leads = data.load(), data.read_jsonl(data.LEADS)
    by_key = {x["key"]: x for x in leads}
    for n in new:
        n = dict(n)
        lead = by_key.get(n.pop("lead", None))
        r = {**json.loads(json.dumps(data.DEFAULTS)), "checked": data.today().isoformat(), **n}
        if lead:
            r["link"] = r["link"] or lead["url"]
            src, key = lead["key"].split(":", 1)
            if src in sources.CREDITS and src not in update.NOTICES:
                r["refs"][src] = key
            lead.update(state="added", why=r["id"], about="")
        rows.append(r)
    keep(rows)
    data.write_jsonl(data.LEADS, leads, "key")


def propose(found):
    rows, leads = data.load(), data.read_jsonl(data.LEADS)
    known, out = {x["url"].rstrip("/") for x in leads}, []
    for f in found:
        thing = sources.item("search", f["url"], f["name"], f["url"], f.get("org"), f.get("about"), f.get("deadline"))
        r = update.match(thing, rows)
        if r or f["url"].rstrip("/") in known:
            out.append(f"이미 있음: {f['name']} → {r['id'] if r else '후보 목록'}")
            continue
        leads.append({**{k: thing[k] for k in ("key", "name", "org", "url", "about", "deadline")}, "found": data.today().isoformat(), "state": "new", "why": ""})
        known.add(f["url"].rstrip("/"))
        out.append(f"후보로 올림: {f['name']}")
    data.write_jsonl(data.LEADS, leads, "key")
    return "\n".join(out)


def skip(keys, why):
    leads = data.read_jsonl(data.LEADS)
    unknown = set(keys) - {x["key"] for x in leads}
    if unknown:
        raise SystemExit(f"없는 후보: {sorted(unknown)}")
    for x in leads:
        if x["key"] in keys:
            x.update(state="skipped", why=why, about="")
    data.write_jsonl(data.LEADS, leads, "key")


def same(key, program):
    """후보가 이미 있는 프로그램이면 둘을 이어 둔다. 다음부터는 그 목록의 변화가 이 프로그램에 붙는다."""
    rows, leads = data.load(), data.read_jsonl(data.LEADS)
    lead, r = next(x for x in leads if x["key"] == key), next(r for r in rows if r["id"] == program)
    src, number = key.split(":", 1)
    if src not in update.NOTICES:
        r["refs"].setdefault(src, number)
    lead.update(state="same", why=program, about="")
    keep(rows)
    data.write_jsonl(data.LEADS, leads, "key")


def keep(rows):
    wrong = data.problems([{k: r.get(k) for k in r} for r in rows])
    if wrong:
        raise SystemExit("\n".join(wrong[:20]))
    data.save(rows)
