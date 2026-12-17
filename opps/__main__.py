"""쓰는 법: python3 -m opps <명령>

  update [roll] [sync] [watch]   토큰 없이 갱신한다. 아무것도 안 적으면 셋 다 한다
  queue [건수|all]               사람이 볼 것을 짧게 보여 준다
  show <id...>                   한 건의 모든 칸과, 지금 페이지에 적힌 마감·상태 문구
  find <낱말...>                 이미 있는지 찾는다
  set <id> 칸=값 ...             고친다. 값은 JSON이나 글자
  done <id...>                   봤는데 고칠 것이 없다
  lead <파일.jsonl>              직접 찾은 것을 후보로 올린다(name, url). 이미 있는 것은 걸러 준다
  add <파일.jsonl>               새로 더한다. lead에 후보 열쇠를 적는다
  same <후보 열쇠> <id>          후보가 이미 있는 프로그램이면 둘을 잇는다
  skip <후보 열쇠...> -- <까닭>  후보를 넣지 않기로 한다
  venues [분야 | 주소...]        학회 누리집에서 새 여비·봉사·컨소시엄 안내를 찾는다
  check                          데이터를 검사한다
  build                          site/index.html을 만든다
"""
import json
import sys

from . import build, data, review, update, venues, watch


def value(text):
    try:
        return json.loads(text)
    except ValueError:
        return text


def main(argv):
    command, args = (argv[0], argv[1:]) if argv else ("", [])
    if command == "update":
        print("\n".join(update.run(args or ("roll", "sync", "watch"))))
    elif command == "queue":
        print(review.show(everything=args == ["all"], limit=int(args[0]) if args and args[0].isdigit() else 40))
    elif command == "show":
        for r in data.load():
            if r["id"] in args:
                print(json.dumps(r, ensure_ascii=False, indent=1))
                reach, found = watch.look(r["link"]) if r["link"] else ("주소 없음", {})
                print(f"지금 페이지: {reach}")
                for when, near in found.items():
                    print(f"  [{when}] …{near}…")
    elif command == "find":
        for r in data.load():
            if all(a.lower() in f"{r['id']} {r['name']} {r['org']} {r['link']}".lower() for a in args):
                print(review.line(r))
    elif command == "set" and len(args) > 1:
        print(review.put(args[0], {k: value(v) for k, v in (a.split("=", 1) for a in args[1:])}))
    elif command == "done" and args:
        review.done(args)
    elif command == "lead" and len(args) == 1:
        with open(args[0], encoding="utf-8") as f:
            print(review.propose([json.loads(line) for line in f if line.strip()]))
    elif command == "add" and len(args) == 1:
        with open(args[0], encoding="utf-8") as f:
            review.add([json.loads(line) for line in f if line.strip()])
    elif command == "same" and len(args) == 2:
        review.same(*args)
    elif command == "skip" and "--" in args:
        cut = args.index("--")
        review.skip(args[:cut], " ".join(args[cut + 1:]))
    elif command == "venues":
        web_args = [a for a in args if a.startswith("http")]
        print(venues.run(args[0] if args and not web_args else None, web_args))
    elif command == "check":
        wrong = data.problems(data.load())
        print("\n".join(wrong) or "문제 없음")
        return bool(wrong)
    elif command == "build":
        print(build.run())
    else:
        print(__doc__)
        return command != ""
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
