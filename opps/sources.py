"""다른 사람이 관리하는 목록과 국내 공고판을 읽어 같은 꼴로 바꾼다.

한 항목은 {src, key, name, org, url, about, deadline, open, abroad, seen}이다.
deadline은 원본이 날짜로 준 것만 넣고, open은 열림(True)·닫힘(False)·모름(None)이다.
seen은 그 목록이 마지막으로 확인한 날, abroad가 참이면 한국에서 낼 수 없다고 원본이 밝힌 것이라 후보로 올리지 않는다.
"""
import html
import json
import re

from . import web

# 원본 이름, 주소, 사용 조건. 페이지 아래와 README의 출처 표시도 이것으로 만든다.
CREDITS = {
    "aisafety": ("AISafety.com", "https://www.aisafety.com/developers", "CC BY 4.0"),
    "arf": ("AI Research Funding", "https://airesearchfunding.org/", "CC0"),
    "grants": ("Awesome Grants", "https://github.com/yueyueL/awesome-grants", "CC0"),
    "mlss": ("Awesome MLSS", "https://github.com/awesome-mlss/awesome-mlss", "MIT"),
    "vitercik": ("Vitercik Group awards list", "https://vitercik.github.io/awards/", "이름과 주소만 참고"),
    "iris": ("범부처통합연구지원시스템(IRIS)", "https://www.iris.go.kr/", "공고 제목과 주소"),
    "nipa": ("정보통신산업진흥원 사업공고", "https://www.nipa.kr/home/2-2", "공고 제목과 주소"),
    "pytorchkr": ("PyTorch 한국 사용자 모임 행사 게시판", "https://discuss.pytorch.kr/c/promotion/12", "글 제목과 주소"),
    "contest": ("IT·AI 공모전 주간 모음", "https://github.com/ysl-bots/Contest-Subscribe-IT", "대회 이름과 주소"),
    "snu": ("서울대 컴퓨터공학부 공지", "https://cse.snu.ac.kr/community/notice", "공지 제목과 주소"),
}
ISO = re.compile(r"20\d\d-\d\d-\d\d")


def item(src, key, name, url, org="", about="", deadline=None, open=None, abroad=False, seen=""):
    squeeze = lambda s: re.sub(r"\s+", " ", html.unescape(str(s or ""))).strip()
    deadline = deadline if deadline and ISO.fullmatch(deadline[:10]) else None
    return {"src": src, "key": f"{src}:{key}", "name": squeeze(name), "org": squeeze(org), "url": url or "",
            "about": squeeze(about)[:240], "deadline": deadline and deadline[:10], "open": open, "abroad": abroad, "seen": seen or ""}


def need(status, text, what):
    if status != 200 or not text:
        raise RuntimeError(f"{what}: HTTP {status}")
    return text


def aisafety():
    out = []
    for part in ("funding", "training", "events"):
        status, _, text = web.get(f"https://www.aisafety.com/api/v1/{part}")
        for d in json.loads(need(status, text, part))["data"]:
            state = (d.get("applicationStatus") or "").lower()
            is_open = True if "open" in state and "not" not in state else False if "closed" in state else None
            about = " · ".join(str(x) for x in (d.get("grantSize"), d.get("stipend"), d.get("mode"), d.get("location"), d.get("description")) if x)
            if part == "events" and not re.search(r"stipend|travel (?:support|grant)|funded|scholarship|bursar", about, re.I):
                continue
            out.append(item("aisafety", d["id"], d["name"], d.get("url"), d.get("host", ""), about, d.get("deadline") or d.get("applicationsClose"), is_open, seen=d.get("lastModified")))
    return out


def arf():
    status, _, text = web.get("https://airesearchfunding.org/", timeout=60)
    start = need(status, text, "arf").index("const DATA = ") + len("const DATA = ")
    rows, _ = json.JSONDecoder().raw_decode(text[start:])
    out = []
    for d in rows:
        limit = d.get("country_limit") or ""
        abroad = bool(limit) and not re.search(r"worldwide|most countries|anywhere|korea|asia", limit, re.I)
        skip = d["kind"] in ("fiscal sponsor", "platform, not a funder", "accelerator or investment", "bug bounty") or d["status_class"] in ("discontinued", "could not verify")
        about = " · ".join(x for x in (d["kind"], d.get("amount"), d.get("topic_limits"), d.get("eligibility_quote")) if x)
        is_open = {"open": True, "closed": False, "past deadline": False, "not yet open": False}.get(d["status_class"])
        out.append(item("arf", d["url"], d["name"], d["url"], d.get("runner"), about, d.get("deadline_parsed"), is_open, abroad or skip, d.get("last_verified")))
    return out


def grants():
    status, _, text = web.get("https://raw.githubusercontent.com/yueyueL/awesome-grants/main/data/grants.json")
    rows = json.loads(need(status, text, "grants"))
    rows = rows if isinstance(rows, list) else next(v for v in rows.values() if isinstance(v, list))
    out = []
    for d in rows:
        fields = " ".join(map(str, (d.get("domains") or [])))
        region = str(d.get("region") or "")
        # 전 분야 목록이라 컴퓨터·AI나 분야 무관인 것, 그중 지역 제한이 없는 것만 본다
        wanted = re.search(r"computer|ai\b|artificial|all|any|multi", fields, re.I) and re.search(r"global|international|world|asia|korea", region, re.I)
        out.append(item("grants", d["url"], d["name"], d["url"], d.get("organization"), " · ".join(str(d.get(k) or "") for k in ("amount", "audience", "region", "description")), None, None, not wanted))
    return out


def mlss():
    status, _, text = web.get("https://raw.githubusercontent.com/awesome-mlss/awesome-mlss/HEAD/site/_data/summerschools.yml")
    out = []
    for block in re.split(r"(?m)^- ", need(status, text, "mlss"))[1:]:
        at = lambda k: (re.search(rf"(?m)^\s*{k}:\s*(.+)$", block) or ["", ""])[1].strip().strip("\"'")
        out.append(item("mlss", at("id"), at("full_name") or at("title"), at("link"), "", f"{at('place')} · {at('date')} · {at('note')}", at("deadline")))
    return out


def vitercik():
    status, _, text = web.get("https://vitercik.github.io/awards/")
    start = need(status, text, "vitercik").index("var DATA=") + len("var DATA=")
    rows, _ = json.JSONDecoder().raw_decode(text[start:])
    return [item("vitercik", d["id"], d["p"], d.get("l") or d.get("u") or d.get("url") or "", d.get("s"), d.get("ty"), None, None, d.get("com") in ("stanford", "or", "siam")) for d in rows]


# 국내 공고판은 제목만 보므로, 연구자·학생에게 주는 것 같은 제목만 남긴다
KR_YES = re.compile(r"AI|인공지능|GPU|컴퓨팅|디지털|소프트웨어|SW|데이터|연구자|신진|박사후|포닥|석·?박사|대학원|펠로|해외|국제|파견|연수|인턴|챌린지|경진|공모전|논문|학술|포럼|캠프|스쿨|크레딧|이공|과학기술", re.I)
KR_NO = re.compile(r"농업|농촌|축산|수산|해양|원자력|에너지|건설|국방|의약|재활|산림|식품|항공|기상|소상공인|사업화|수행기관|용역|입찰|센터 (?:모집|선정)|운영기관|전문기관|평가위원|수강|졸업|학위|논문\s?심사|논문제출|조교|근로장학|기숙사|교환학생|전공|학부대학|채용|면접|국제협력본부|등록금|휴학|복학|계절수업|세미나|강연|설명회|입시|모집요강|시험|행정|예비군|학부생\s?인턴|학자금|국가장학금|대출|예방 교육|안전|타과", re.I)


def kr(title):
    return bool(KR_YES.search(title)) and not KR_NO.search(title)


def iris():
    out = []
    for tab in ("ancmIng", "ancmPre"):
        url = f"https://www.iris.go.kr/contents/retrieveBsnsAncmBtinSituListView.do?ancmPrg={tab}"
        status, _, text = web.get(url)
        rows = re.findall(r"""(?s)<span class="inst_title">(.*?)</span>.*?_view\('(\d+)'[^>]*>(.*?)</a>""", need(status, text, "iris"))
        out += [item("iris", number, title, f"https://www.iris.go.kr/contents/retrieveBsnsAncmView.do?ancmId={number}&ancmPrg={tab}", org, abroad=not kr(title)) for org, number, title in rows]
    return list({i["key"]: i for i in out}.values())


def nipa():
    status, _, text = web.get("https://www.nipa.kr/home/2-2")
    out = []
    for row in re.findall(r"(?s)<tr>(.*?)</tr>", need(status, text, "nipa")):
        m = re.search(r'(?s)href="(/home/2-2/(\d+))">(.*?)</a>', row)
        if not m:
            continue
        title, dates = web.text_of(m[3]), ISO.findall(row)
        out.append(item("nipa", m[2], title, "https://www.nipa.kr" + m[1], "NIPA", "", dates[1] if len(dates) > 1 else None, "<b>종료" not in row, not kr(title)))
    return out


def snu():
    out = []
    for page in (1, 2, 3):
        status, _, text = web.get(f"https://cse.snu.ac.kr/api/v2/notice?pageNum={page}")
        for d in json.loads(need(status, text, "snu"))["searchList"]:
            out.append(item("snu", d["id"], d["title"], f"https://cse.snu.ac.kr/community/notice/{d['id']}", "", d["createdAt"][:10], abroad=not kr(d["title"])))
    return list({i["key"]: i for i in out}.values())


CONTEST = re.compile(r"경진|챌린지|challenge|공모|해커톤|hackathon|대회|장학|펠로", re.I)
CONTEST_NO = re.compile(r"교육생|부트캠프|취업|창업|새싹|캠퍼스|아이디어 공모|숏폼|영상 공모|콘텐츠|월간 해커톤|채용|튜터|마감 AI|모아봤|밋업|meetup|청소년|고등학생", re.I)


def pytorchkr():
    """데이콘 대회가 거의 다 올라온다."""
    out = []
    for page in (0, 1):
        status, _, text = web.get(f"https://discuss.pytorch.kr/c/promotion/12.json?page={page}")
        for d in json.loads(need(status, text, "pytorchkr"))["topic_list"]["topics"]:
            title = d["title"]
            out.append(item("pytorchkr", d["id"], title, f"https://discuss.pytorch.kr/t/{d['id']}", "", d["created_at"][:10],
                            abroad=not CONTEST.search(title) or bool(CONTEST_NO.search(title))))
    return list({i["key"]: i for i in out}.values())


def won(text):
    """"총 1,700만원; 대상 500만 원" 같은 글에서 가장 큰 금액(만 원)을 준다."""
    unit = {"억": 10000, "천만": 1000, "백만": 100, "만": 1}
    found = [float(n) * unit[u] for n, u in re.findall(r"(\d+(?:\.\d+)?)\s*(억|천만|백만|만)", text.replace(",", ""))]
    return max(found + [float(n) / 1e4 for n in re.findall(r"(\d{7,})\s*원", text.replace(",", ""))], default=0)


def contest():
    """상금이 1,000만 원을 넘는 AI·데이터 대회만 본다."""
    status, _, text = web.get("https://api.github.com/repos/ysl-bots/Contest-Subscribe-IT/issues?state=all&per_page=3")
    out = []
    for issue in json.loads(need(status, text, "contest")):
        for m in re.finditer(r"### \[(.*?)\]\((\S+?)\)\n\*\*마감\*\* (\S+).*?\*\*주최\*\* (.*?) ·.*?\n(.*?)(?=\n### |\n## |\Z)", issue["body"] or "", re.S):
            prize = re.search(r"상금: (.*)", m[5])
            wanted = prize and won(prize[1]) >= 1000 and re.search(r"AI|인공지능|데이터|로봇|보안|반도체|SW|알고리즘|영상|음성", m[1], re.I) and not CONTEST_NO.search(m[1] + m[5])
            out.append(item("contest", m[2], m[1].replace("\\|", "|"), m[2], m[4], prize[1] if prize else "", m[3], None, not wanted))
    return list({i["key"]: i for i in out}.values())


ALL = {"aisafety": aisafety, "arf": arf, "grants": grants, "mlss": mlss, "vitercik": vitercik, "iris": iris, "nipa": nipa, "snu": snu, "pytorchkr": pytorchkr, "contest": contest}
