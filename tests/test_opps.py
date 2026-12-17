import datetime as dt
import unittest

from opps import data, review, sources, update, watch, web

TODAY = dt.date(2026, 12, 17)


def program(**changes):
    base = {**data.DEFAULTS, "id": "a", "name": "Foo Fellowship", "org": "Foo", "kind": "fellowship", "gives": "돈", "who": ["phd"],
            "checked": "2026-12-01", "typical_months": [], "refs": {}}
    return {**base, **changes}


class Data(unittest.TestCase):
    def test_real_data_is_valid(self):
        self.assertEqual(data.problems(data.load()), [])

    def test_bad_rows_are_caught(self):
        self.assertEqual(data.problems([program()]), [])
        for bad in ({"kind": "x"}, {"deadline": "Jan 5"}, {"worth": "5만 원"}, {"who": ["dog"]}, {"typical_months": [13]}, {"fields": ["dance"]}, {"link": "javascript:alert(1)"}, {"id": "A b"}):
            self.assertTrue(data.problems([program(**bad)]), bad)

    def test_date_without_time_lasts_until_midnight_in_korea(self):
        at = lambda s: dt.datetime.fromisoformat(s)
        self.assertFalse(data.is_past("2026-12-17", at("2026-12-17T23:00:00+09:00")))
        self.assertTrue(data.is_past("2026-12-17", at("2026-12-18T00:00:01+09:00")))
        self.assertFalse(data.is_past("2026-12-17T23:59:00-12:00", at("2026-12-18T20:58:00+09:00")))

    def test_worth_in_won(self):
        self.assertEqual(data.to_krw("KRW 5000"), 5000)
        self.assertEqual(data.to_krw("USD 100"), 135400)
        self.assertIsNone(data.to_krw(""))


class Watch(unittest.TestCase):
    def test_finds_dates_near_deadline_words(self):
        for text, want in (("Applications close January 15, 2027.", "2027-01-15"), ("deadline: 15 Jan 2027", "2027-01-15"),
                           ("접수 기간: 2027. 1. 5 ~", "2027-01-05"), ("신청 마감 2027년 3월 2일", "2027-03-02"), ("Apply by March 3", "03-03")):
            self.assertIn(want, watch.signals(text, TODAY), text)

    def test_ignores_past_and_unrelated_dates(self):
        self.assertEqual(watch.signals("Applications closed on January 15, 2025.", TODAY).keys() & {"2025-01-15"}, set())
        self.assertEqual(watch.signals("Posted by Kim, June 3, 2027, in Seoul", TODAY), {})

    def test_reads_state(self):
        self.assertIn("closed", watch.signals("Applications are now closed.", TODAY))
        self.assertIn("rolling", watch.signals("We review on a rolling basis", TODAY))

    def test_compare_reports_only_what_matters(self):
        page = lambda signals, reach="ok": {"reach": reach, "signals": signals}
        self.assertEqual(watch.compare(page({}), page({}), TODAY), [])
        self.assertEqual(len(watch.compare(page({}), page({"2027-03-01": "due"}), TODAY)), 1)
        self.assertEqual(watch.compare(page({"2026-12-01": "due"}), page({}), TODAY), [])          # 지난 날짜는 사라져도 된다
        self.assertEqual(watch.compare(page({"open": "x"}), page({}, "blocked"), TODAY), [])       # 잠깐 막힌 것은 변화가 아니다
        self.assertEqual(watch.compare(page({}), page({}, "gone"), TODAY), ["페이지가 없어짐"])
        self.assertEqual(watch.compare(page({}, "gone"), page({}, "gone"), TODAY), [])


class Match(unittest.TestCase):
    def same(self, a, b, ua="", ub=""):
        return bool(update.likeness(a, ua, b, ub))

    def test_same_program(self):
        self.assertTrue(self.same("첨단 GPU 활용 지원 사업", "2026년「첨단 GPU 활용 지원 사업」 베타서비스 참여자 모집 공고"))
        self.assertTrue(self.same("KRAFTON AI Fellowship Program 5기", "2027 KRAFTON AI Fellowship Program 5기"))
        self.assertTrue(self.same("Foo", "Bar", "https://www.foo.org/grant/", "http://foo.org/grant"))

    def test_different_programs(self):
        self.assertFalse(self.same("IBM PhD Fellowship", "Google PhD Fellowship"))
        self.assertFalse(self.same("국가슈퍼컴퓨터 6호기 한강 R&D혁신 창의연구", "2026년도 국제협력 분야 정책연구과제 (글로벌 R&D 사업모델)"))
        self.assertFalse(self.same("A", "B", "https://docs.google.com/x", "https://docs.google.com/y"))
        self.assertFalse(self.same("금융 AI Challenge", "[경진대회] DEEPX NPU Physical AI Challenge 2027 (~27.1.8(금) 접수기한) - 4천만원 시상(18개팀)", "https://discuss.pytorch.kr/t/1", "https://discuss.pytorch.kr/t/2"))
        self.assertFalse(self.same("가나 대회", "다라 장학금", "https://a.kr/view.do?id=1", "https://a.kr/view.do?id=2"))
        self.assertTrue(self.same("가나 대회", "다라", "https://a.kr/view.do?id=1", "https://a.kr/view.do?id=1&utm_source=x"))


class Update(unittest.TestCase):
    def test_roll_moves_past_deadline_to_next_cycle(self):
        r, queue = program(status="open", deadline="2020-01-15", deadline_kind="official", cadence="yearly", recheck=True), {}
        update.roll([r], queue)
        self.assertEqual((r["status"], r["deadline"], r["typical_months"], r["recheck"]), ("closed-recurs", None, [1], False))
        self.assertTrue(r["last_cycle"].startswith("2020: ~1/15"))
        once = program(status="open", deadline="2020-01-15", cadence="once")
        update.roll([once], queue)
        self.assertEqual(once["status"], "ended")

    def sync(self, r, thing):
        real, sources.ALL = sources.ALL, {thing["src"]: lambda: [thing]}
        leads, queue, told = [], {}, {}
        try:
            update.sync([r], leads, queue, told)
            first = dict(queue)
            queue.clear()
            update.sync([r], leads, queue, told)
            return first, queue, leads
        finally:
            sources.ALL = real

    def test_sync_fills_missing_deadline(self):
        r = program(name="Foobar Residency", status="closed-recurs", link="https://foo.org/a")
        self.sync(r, sources.item("arf", "k", "Foobar Residency", "https://foo.org/a", deadline="2099-01-01", open=True, seen="2026-12-10"))
        self.assertEqual((r["deadline"], r["deadline_kind"], r["recheck"], r["status"]), ("2099-01-01", "list", True, "open"))

    def test_sync_tells_a_conflict_once(self):
        r = program(name="Foobar Residency", status="open", deadline="2099-02-01", deadline_kind="official", link="https://foo.org/a")
        first, second, _ = self.sync(r, sources.item("arf", "k", "Foobar Residency", "https://foo.org/a", deadline="2099-01-01", open=True, seen="2026-12-10"))
        self.assertIn("마감이 다름", first["a"][0])
        self.assertEqual(second, {})
        self.assertEqual(r["deadline"], "2099-02-01")

    def test_newer_check_of_ours_wins(self):
        r = program(name="Foobar Residency", status="paused", link="https://foo.org/a", checked="2026-12-16")
        first, _, _ = self.sync(r, sources.item("arf", "k", "Foobar Residency", "https://foo.org/a", open=True, seen="2026-12-08"))
        self.assertEqual(first, {})

    def test_unknown_thing_becomes_a_lead_unless_abroad(self):
        _, _, leads = self.sync(program(), sources.item("arf", "k", "Quux Prize", "https://quux.org/p", open=True))
        self.assertEqual([x["key"] for x in leads], ["arf:k"])
        _, _, leads = self.sync(program(), sources.item("arf", "k", "Quux Prize", "https://quux.org/p", open=True, abroad=True))
        self.assertEqual(leads, [])


class Sources(unittest.TestCase):
    def test_korean_title_filter(self):
        for good in ("2027년 AI 연구자 해외연수 지원 공고", "2027 KRAFTON AI Fellowship Program 5기", "첨단 GPU 활용 지원 사업"):
            self.assertTrue(sources.kr(good), good)
        for bad in ("2027년도 농업과학기술 연구개발사업 공모", "[대학원 입시] 2027학년도 면접 안내", "2027학년도 1학기 국가장학금 신청 안내"):
            self.assertFalse(sources.kr(bad), bad)


class Web(unittest.TestCase):
    def test_text_drops_scripts(self):
        self.assertEqual(web.text_of("<p>a&amp;b</p><script>x</script><style>y</style>"), "a&b")

    def test_korean_url(self):
        self.assertEqual(web.ascii_url("https://a.kr/공고?q=가#x"), "https://a.kr/%EA%B3%B5%EA%B3%A0?q=%EA%B0%80")


class Review(unittest.TestCase):
    def test_due_lists_only_unreadable_pages(self):
        month = data.today().month
        r = program(status="closed-recurs", typical_months=[month], checked="2020-01-01", id="zz-not-in-state")
        self.assertIn("zz-not-in-state", review.due([r]))
        self.assertEqual(review.due([{**r, "checked": data.today().isoformat()}]), {})


if __name__ == "__main__":
    unittest.main()
