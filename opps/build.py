"""data/programs.jsonl로 site/index.html 한 장을 만든다. 검색 결과만 본 것은 페이지에 넣지 않는다."""
import html
import json
import os

from . import data, sources

FIELDS = ("id", "name", "org", "kind", "gives", "who", "who_note", "korea", "submitter", "status", "deadline", "deadline_kind",
          "typical_months", "last_cycle", "note", "link", "source", "recheck", "checked", "effort", "grade", "fields", "domestic")


def public(r):
    via = next((sources.CREDITS[k][0] for k in r["refs"] if k in sources.CREDITS), "") if r["source"] == "list" else ""
    return {**{k: r[k] for k in FIELDS}, "krw": data.to_krw(r["worth"]), "via": via}


def run():
    rows = data.load()
    wrong = data.problems(rows)
    if wrong:
        raise SystemExit("\n".join(wrong))
    shown = [public(r) for r in rows if r["source"] != "search-only"]
    # 저장소 주소는 배포할 때만 안다. 없으면 '틀린 것 알리기'와 저장소 링크를 빼고 만든다
    repo = os.environ.get("REPO_URL", "")
    lists = ", ".join(f'<a href="{url}" target="_blank" rel="noopener">{html.escape(name)}</a>({html.escape(terms)})'
                      for key, (name, url, terms) in sources.CREDITS.items() if key in ("aisafety", "arf", "grants", "mlss"))
    credits = f"다음 목록에서도 가져왔다: {lists}."
    if repo:
        credits += f' 데이터와 코드는 <a href="{repo}" target="_blank" rel="noopener">GitHub</a>에 있다. 빠진 것이나 틀린 것은 이슈로 알린다.'
    parts = {
        "/*CSS*/": (data.ROOT / "site/style.css").read_text(encoding="utf-8"),
        "/*DATE*/": max(r["checked"] for r in rows),
        "/*CREDITS*/": credits,
        "/*REPO*/": json.dumps(repo),
        "/*DATA*/": json.dumps(shown, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
    }
    page = (data.ROOT / "site/template.html").read_text(encoding="utf-8")
    for mark, text in parts.items():
        page = page.replace(mark, text)
    (data.ROOT / "site/index.html").write_text(page, encoding="utf-8")
    return f"전체 {len(rows)}건, 페이지 {len(shown)}건, {len(page.encode()) // 1024}KB"
