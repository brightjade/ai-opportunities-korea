# 고치고 더하기

데이터는 `data/programs.jsonl` 하나다. 한 줄이 프로그램 하나다.

```sh
python3 -m opps find qualcomm                       # 이미 있는지 본다
python3 -m opps set <id> deadline=2027-03-15 deadline_kind=official status=open source=official
python3 -m opps add new.jsonl                       # 새 줄. 빠진 칸은 기본값으로 채운다
python3 -m opps check && python3 -m unittest -q
```

`set`은 확인한 날(`checked`)을 오늘로 바꾸고 `마감 재확인` 표시를 지운다.

## 넣는 기준

- AI 연구자가 **지원하거나 신청해서** 무언가를 받는 것. 일반 채용, 유료 강의, 회사 창업 지원은 넣지 않는다.
- **한 학교 구성원만 되는 것은 넣지 않는다.** 여러 학교가 해당되는 제도(예: 학교가 계약한 소프트웨어)는 학교 이름 없이 넣고, 내 학교가 되는지 확인하는 방법을 적는다.
- **누가 읽어도 맞는 말로 적는다.** "우리 학교는 없다", "우리 연구실에 맞다"처럼 적는 사람의 사정은 쓰지 않는다.
- **`gives`, `who_note`, `note`, `last_cycle`은 음슴체로 쓴다.** "지도교수 추천이 필요함", "4월쯤 열림"처럼 끝낸다. 읽는 사람이 할 일은 "공고에서 확인할 것"으로 적는다.
- 한국에서 안 되는 것도 유명하면 넣고 `korea`를 `no`로 둔다.
- 공식 페이지를 직접 보고 적는다. 못 봤으면 `source`를 그대로 적는다.

## 칸

| 칸 | 적는 것 |
| --- | --- |
| `id` | 영어 소문자와 붙임표. 한 번 정하면 바꾸지 않는다(사람들이 별표를 해 둔 열쇠다) |
| `kind` | `credits` `compute` `software` `grant` `fellowship` `award` `competition` `travel` `early-career` `school` `service` |
| `gives`, `worth` | 받는 것을 한 줄로. `worth`는 한 사람이나 한 팀이 받을 수 있는 가장 큰 값을 `USD 50000`처럼. 기간이 적혀 있으면 모두 더하고 없으면 1년치. 대회는 1등 상금. 전체 예산만 나와 있으면 비운다 |
| `who`, `who_note` | `undergrad` `masters` `phd` `postdoc` `faculty` `lab` `anyone`과 자세한 조건 |
| `korea` | 한국에서 낼 수 있나: `yes` `no` `unclear`. 국제 학회와 학술단체가 주는 것은 공식 페이지에 나라 제한이 없으면 `yes` |
| `submitter` | 누가 내나: `self` `advisor` `department` `institution` `other` |
| `status` | `open` `rolling`(상시) `upcoming`(공고 전) `closed-recurs`(다음 회차 있음) `paused` `ended` `unknown` |
| `deadline`, `deadline_kind` | 공고에 적힌 마감만. 시각과 시간대를 알면 `2026-12-20T23:59:00-12:00`. 어디서 봤는지는 `official`이나 `list`(다른 목록) |
| `typical_months`, `last_cycle`, `cadence` | 지난 회차로 미룬 마감 달과 근거. `yearly` `twice-yearly` `quarterly` `monthly` `biennial` `rolling` `once` `unknown` |
| `effort` | `low` 양식 한 장, `medium` 글 1~3쪽, `high` 제안서나 결과물 |
| `source`, `checked`, `recheck` | `official`(프로그램 페이지나 주관 기관이 낸 공고문) `list` `secondary` `search-only`, 확인한 날, 마감을 다시 봐야 하는지 |
| `grade` | AI 연구실에서의 쓸모. `a` 추천, `b` 볼 만함, 나머지는 빈칸. 한 분야(NLP, AI safety, 비전 등)에만 맞는 것은 좋아도 `b`까지다 |
| `fields` | 한 분야에만 맞는 것이면 그 분야. `nlp` `vision` `speech` `robotics` `systems`(ML 시스템·하드웨어·HPC) `security` `software`(데이터베이스·네트워크·소프트웨어) `hci` `science`(의료·과학) `safety`. 분야를 안 가리면 빈 목록 |
| `domestic` | 주는 곳이 국내 기관이면 `true` |
| `refs` | 다른 목록의 같은 항목. 스크립트가 채운다 |
