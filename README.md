# 한국 AI 연구자를 위한 지원 프로그램 목록

AI를 연구하는 학부생, 대학원생, 포닥, 교수가 한국에서 낼 수 있는 외부 지원을 모은 목록이다.
API·GPU 크레딧, 연구비, 펠로우십, 장학금, 상, 학회 여비, 여름학교, 대회, 심사·운영 역할이 들어 있다.

**[목록 열기 → brightjade.github.io/ai-opportunities-korea](https://brightjade.github.io/ai-opportunities-korea/)**

[![목록 화면: 지원 대상과 종류로 거르고 마감과 금액으로 정렬한다](site/preview.png)](https://brightjade.github.io/ai-opportunities-korea/)

- **한국에서 되는지**를 항목마다 적는다. 안 되는 것도 남겨 두어 다시 찾아보지 않게 한다.
- **국내 프로그램**이 200건쯤 들어 있다. 정부 사업, 재단 장학금, 기업 펠로우십은 영어 목록에 거의 없다.
- **다음 회차**를 알 수 있다. 지금 닫혀 있어도 지난 회차의 달로 연간 일정을 만든다.
- 지원 대상·접수 상태·종류·분야로 거르고, 추천·마감·금액·준비량으로 정렬한다. 낼 만한 것은 `즐겨찾기`에, 이미 낸 것은 `지원 완료`에 모은다.

비슷한 목록이 더 맞을 때도 있다. 소속 없는 연구자는 [AI Research Funding](https://airesearchfunding.org/), 여름학교는 [Awesome MLSS](https://awesome-mlss.com), AI safety는 [AISafety.com](https://www.aisafety.com/funding)을 같이 본다.

## 목록 믿고 쓰기

항목마다 어디서 확인했는지 적혀 있다.

| 표시 | 뜻 |
| --- | --- |
| 공식 페이지 | 프로그램 페이지나 주관 기관이 낸 공고문에서 직접 확인했다 |
| 다른 목록 | 관리되는 공개 목록에서 가져왔다. 어느 목록인지 적는다 |
| 2차 자료 | 대학 공지나 기사로만 확인했다. 국내 프로그램의 절반쯤이 아직 여기에 있다 |

페이지에 안 나오는 항목은 검색 결과만 본 것이다(`data/programs.jsonl`의 `source`가 `search-only`).
`추천`은 AI 연구실에서의 쓸모를 Claude가 매긴 것이고, 인기나 경쟁률이 아니다. 한 분야에만 맞는 것은 좋아도 "볼 만함"에 둔다.
분야마다 찾은 깊이가 다르다. NLP·비전·음성·로봇·시스템·보안·AI safety는 학회와 단체를 하나씩 확인했고, 의료·과학과 HCI는 그만큼 훑지 못했다. 빠진 것을 알려 주면 채운다.
마감과 자격은 바뀔 수 있으니 신청 전에 공식 페이지에서 다시 확인한다.

## 참여하기

빠진 프로그램이나 틀린 내용은 이슈로 알려 주면 된다. 직접 고치려면 [CONTRIBUTING.md](CONTRIBUTING.md)를 본다.

## 갱신

매주 스크립트가 모든 프로그램 페이지와 다른 목록, 국내 공고판을 읽고 바뀐 것만 이슈에 적는다. LLM도 유료 API도 쓰지 않는다.
사람이나 코딩 에이전트는 그 이슈에 나온 것만 확인한다. 자세한 절차는 [MAINTAINING.md](MAINTAINING.md)에 있다.

```sh
python3 -m opps build     # site/index.html을 만든다. Python 3.11 이상, 설치할 것 없음
python3 -m opps           # 명령 목록
```

## 출처와 라이선스

코드는 [MIT](LICENSE), 데이터(`data/`)는 [CC BY 4.0](LICENSE-DATA)이다.
[AISafety.com](https://www.aisafety.com/developers)(CC BY 4.0), [AI Research Funding](https://airesearchfunding.org/)(CC0), [Awesome Grants](https://github.com/yueyueL/awesome-grants)(CC0), [Awesome MLSS](https://github.com/awesome-mlss/awesome-mlss)(MIT)에서 일부를 가져왔고, 어느 항목인지 `refs`에 남겼다.
각 프로그램을 운영하는 기관과는 관계가 없다.
