"""Validate the question bank and refresh the offline exam page."""
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
PAGES = {"java": 213, "sql": 42, "mysql": 2, "general": None, "tdsql": None}
LEVELS = {"基础", "进阶", "综合"}
BANK_MARKER = r'(<script id="bank" type="application/json">).*?(</script>)'


def load_bank():
    bank = []
    ids = set()
    stems = set()
    for path in sorted((ROOT / "bank").glob("*.json")):
        for question in json.loads(path.read_text(encoding="utf-8-sig")):
            name = question["id"]
            assert name not in ids, f"重复题号 {name}"
            ids.add(name)
            assert question["stem"] not in stems, f"重复题干 {name}"
            stems.add(question["stem"])
            for key in ("topic", "stem", "explanation"):
                assert question[key].strip(), f"{name} 缺少 {key}"
            assert question["level"] in LEVELS, name
            assert question["type"] in {"single", "multiple", "boolean"}, name
            options = question["options"]
            answer = question["answer"]
            assert len(options) == len(set(options)) and all(text.strip() for text in options), name
            assert 2 <= len(options) <= 8, name
            assert 0 < len(answer) < len(options) and len(answer) == len(set(answer)), name
            assert all(type(i) is int and 0 <= i < len(options) for i in answer), name
            assert (question["type"] == "multiple") == (len(answer) > 1), name
            if question["type"] == "boolean":
                assert len(options) == 2, name
            assert question["sources"], f"{name} 缺少出处"
            for source in question["sources"]:
                limit = PAGES[source["file"]]
                if limit is not None:
                    assert type(source.get("page")) is int and 1 <= source["page"] <= limit, name
                assert source.get("page") or source["section"].strip(), name
            bank.append(question)
    assert bank, "题库为空"
    return bank


def main():
    bank = load_bank()
    path = ROOT / "index.html"
    encoded = json.dumps(bank, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    html, count = re.subn(BANK_MARKER, lambda m: m[1] + encoded + m[2], path.read_text(encoding="utf-8-sig"), flags=re.S)
    assert count == 1, "网页缺少唯一的题库脚本"
    path.write_text(html, encoding="utf-8")
    print(f"共 {len(bank)} 题")
    print("材料", dict(Counter(q["sources"][0]["file"] for q in bank)))
    print("难度", dict(Counter(q["level"] for q in bank)))
    print("题型", dict(Counter(q["type"] for q in bank)))


if __name__ == "__main__":
    main()
