"""ID 검사의 공통 로직 — 매핑(notes/FEATURE_MAP.md)과 테스트 주석의 고유 ID를 맞춰 본다.

규칙은 CLAUDE.md 「이름 규칙」의 「고유 ID」를 따른다. 문제를 찾으면 한 줄씩 돌려준다(없으면 빈 목록).
"""

import ast
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_PATH = APP / "notes" / "FEATURE_MAP.md"

DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
NUMBER = r"(?!000)\d{3}"
FEATURE_ID = re.compile(rf"F-({DOMAINS})-({NUMBER})")
TEST_ID = re.compile(rf"T-({DOMAINS})-({NUMBER})-(FUNC|REG|INT|PERF)-({NUMBER})")
ANY_ID = re.compile(r"\b[FT]-[A-Z]+-\d[A-Z0-9-]*")  # 형식이 틀린 ID도 잡으려고 넓게 찾는다
ENTRY = re.compile(r"(\S+) → `?([\w.]+)`?")


def read_rows(text):
    """「기능 ID」로 시작하는 표의 행: [(기능 ID, 테스트 칸)]."""
    rows, inside = [], False
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not line.startswith("|"):
            inside = False
        elif cells[0] == "기능 ID":
            inside = True
        elif inside and not set(cells[0]) <= set("-: "):
            rows.append((cells[0], cells[3] if len(cells) > 3 else ""))
    return rows


def check_map(rows):
    """매핑만 보고 알 수 있는 문제(형식 · 중복 · 기능 번호)와 {라벨: (기능 ID, 테스트 ID 집합)}."""
    errors, tests, seen = [], {}, set()
    if not rows:
        errors.append("매핑에서 기능 행을 찾지 못했다")
    for feature, cell in rows:
        match = FEATURE_ID.fullmatch(feature)
        if not match:
            errors.append(f"기능 ID 형식이 틀림: {feature}")
        if feature in seen:
            errors.append(f"기능 ID 중복: {feature}")
        seen.add(feature)
        if not cell:
            continue  # 아직 테스트를 만들기 전인 기능
        for entry in cell.split("<br>"):
            parts = ENTRY.fullmatch(entry.strip())
            if not parts:
                errors.append(f"{feature}: 테스트 칸의 형식이 「ID → 이름」이 아님: {entry}")
                continue
            test_id, label = parts.groups()
            id_parts = TEST_ID.fullmatch(test_id)
            if not id_parts:
                errors.append(f"테스트 ID 형식이 틀림: {test_id}")
            elif match and id_parts.groups()[:2] != match.groups():
                errors.append(f"{test_id}의 도메인 · 번호가 기능 ID {feature}와 다름")
            if test_id in seen:
                errors.append(f"테스트 ID 중복: {test_id}")
            seen.add(test_id)
            owner, ids = tests.setdefault(label, (feature, set()))
            if owner != feature:
                errors.append(f"{label}이 두 기능에 적혀 있음: {owner} · {feature}")
            ids.add(test_id)
    return errors, tests


def source_tests(source, module):
    """테스트 파일 글에서 {라벨: 테스트 바로 위 주석 한 줄에 적힌 ID 목록}."""
    lines = source.splitlines()
    found = {}
    for cls in [node for node in ast.parse(source).body if isinstance(node, ast.ClassDef)]:
        for node in cls.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                above = lines[first - 2].strip()
                found[f"{module}.{cls.name}.{node.name}"] = ANY_ID.findall(above) if above.startswith("#") else []
    return found


def check_comments(tests, comments):
    """매핑의 테스트와 주석의 ID가 어긋나는 곳."""
    errors = []
    for label, ids in comments.items():
        if label not in tests:
            errors.append(f"매핑에 없는 테스트: {label}")
            continue
        feature, test_ids = tests[label]
        expected = {feature, *test_ids}
        if set(ids) != expected or len(ids) != len(expected):
            errors.append(f"{label}: 주석 {ids or '(ID 없음)'} ≠ 매핑 {sorted(expected)}")
    return errors


def read_source(label):
    """라벨의 모듈 파일 글. 파일이 없으면 None."""
    module = label.rsplit(".", 2)[0]
    path = APP.joinpath(*module.split(".")).with_suffix(".py")
    return (path.read_text(encoding="utf-8"), module) if path.is_file() else None


def find_problems(app, problem):
    """매핑 전체의 형식 · 중복 · 이름과, <app>의 문제 <problem> 테스트 주석을 검사한다."""
    errors, tests = check_map(read_rows(MAP_PATH.read_text(encoding="utf-8")))

    for label in tests:  # 매핑에 적은 테스트가 실제로 있는가
        source = read_source(label)
        if not source or label not in source_tests(*source):
            errors.append(f"매핑에 적은 테스트가 없음: {label}")

    for kind in ("features", "problem"):
        path = APP / app / "tests" / f"test_{problem}_{kind}.py"
        if path.is_file():
            module = f"{app}.tests.{path.stem}"
            errors += check_comments(tests, source_tests(path.read_text(encoding="utf-8"), module))
    return errors
