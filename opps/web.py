"""페이지를 예의 있게 받는다. robots.txt를 지키고, 한 서버에는 한 번에 하나씩 쉬어 가며 부른다."""
import concurrent.futures as cf
import html
import http.client
import re
import time
import urllib.error
import urllib.request
import urllib.robotparser
from urllib.parse import quote, urlsplit, urlunsplit

AGENT = "opportunity-list-checker/1.0"
PAUSE = 1.5
RETRY = 5
LIMIT = 4_000_000


def ascii_url(url):
    p = urlsplit(url)
    return urlunsplit((p.scheme, p.netloc.encode("idna").decode() if not p.netloc.isascii() else p.netloc,
                       quote(p.path, safe="/%:@!$&'()*+,;=~-._"), quote(p.query, safe="=&%/:@!$'()*+,;?~-._"), ""))


def get(url, timeout=25):
    """(상태, 마지막 주소, 본문 글자)를 준다. 접속 자체가 안 되면 상태가 0이다. 잠깐 막힌 것이면 한 번 더 부른다."""
    got = once(url, timeout)
    if got[0] in (0, 429, 500, 502, 503, 504):
        time.sleep(RETRY)
        got = once(url, timeout)
    return got


def once(url, timeout):
    # 언어를 정해 두지 않으면 접속한 나라에 따라 다른 글이 와서 바뀐 것처럼 보인다
    headers = {"User-Agent": AGENT, "Accept": "text/html,application/json,*/*", "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8"}
    request = urllib.request.Request(ascii_url(url), headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as r:
            body, charset = r.read(LIMIT), r.headers.get_content_charset()
            if r.headers.get_content_type() == "application/pdf":
                return r.status, r.url, ""
            if not charset:
                found = re.search(rb'charset=["\']?([\w-]+)', body[:3000])
                charset = found.group(1).decode() if found else "utf-8"
            try:
                return r.status, r.url, body.decode(charset, "replace")
            except LookupError:
                return r.status, r.url, body.decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except (OSError, ValueError, http.client.HTTPException):
        return 0, url, ""


class Robots:
    def __init__(self):
        self.known = {}

    def allows(self, url):
        p = urlsplit(url)
        root = f"{p.scheme}://{p.netloc}"
        if root not in self.known:
            status, _, text = get(root + "/robots.txt", timeout=12)
            rules = urllib.robotparser.RobotFileParser()
            rules.parse(text.splitlines() if status == 200 and "<html" not in text[:500].lower() else [])
            self.known[root] = rules
        return self.known[root].can_fetch(AGENT, url)


def text_of(page):
    page = re.sub(r"(?is)<(script|style|svg|noscript|template)\b.*?</\1>", " ", page)
    page = re.sub(r"(?s)<!--.*?-->|<[^>]+>", " ", page)
    return re.sub(r"\s+", " ", html.unescape(page)).strip()


def fetch_all(urls, workers=24):
    """주소마다 (상태, 마지막 주소, 본문)을 준다. robots.txt가 막으면 상태가 -1이다."""
    by_host = {}
    for url in dict.fromkeys(urls):
        by_host.setdefault(urlsplit(url).netloc, []).append(url)

    def host(urls):
        robots, out = Robots(), {}
        for i, url in enumerate(urls):
            if i:
                time.sleep(PAUSE)
            out[url] = get(url) if robots.allows(url) else (-1, url, "")
        return out

    got = {}
    with cf.ThreadPoolExecutor(workers) as pool:
        for part in pool.map(host, sorted(by_host.values(), key=len, reverse=True)):
            got.update(part)
    return got
