"""Перевіряє Markdown-звіт аудиту на відповідність шаблону навички auditing-ui-accessibility.

Використання: python scripts/validate_report.py report.md
Перевіряє таблицю знахідок: формат і унікальність ID, номер критерію X.Y.Z
з переліку WCAG 2.2 A/AA, відповідність рівня, допустиму серйозність,
заповненість доказу й рекомендації, один критерій на знахідку.
Код завершення: 0 - помилок немає, 1 - знайдено помилки, 2 - файл не прочитано.
"""
import re
import sys

# Критерії WCAG 2.2 рівнів A і AA (4.1.1 Parsing вилучено у 2.2)
CRITERIA = {
    "1.1.1": "A", "1.2.1": "A", "1.2.2": "A", "1.2.3": "A", "1.2.4": "AA", "1.2.5": "AA",
    "1.3.1": "A", "1.3.2": "A", "1.3.3": "A", "1.3.4": "AA", "1.3.5": "AA",
    "1.4.1": "A", "1.4.2": "A", "1.4.3": "AA", "1.4.4": "AA", "1.4.5": "AA",
    "1.4.10": "AA", "1.4.11": "AA", "1.4.12": "AA", "1.4.13": "AA",
    "2.1.1": "A", "2.1.2": "A", "2.1.4": "A", "2.2.1": "A", "2.2.2": "A", "2.3.1": "A",
    "2.4.1": "A", "2.4.2": "A", "2.4.3": "A", "2.4.4": "A", "2.4.5": "AA", "2.4.6": "AA",
    "2.4.7": "AA", "2.4.11": "AA", "2.5.1": "A", "2.5.2": "A", "2.5.3": "A", "2.5.4": "A",
    "2.5.7": "AA", "2.5.8": "AA",
    "3.1.1": "A", "3.1.2": "AA", "3.2.1": "A", "3.2.2": "A", "3.2.3": "AA", "3.2.4": "AA",
    "3.2.6": "A", "3.3.1": "A", "3.3.2": "A", "3.3.3": "AA", "3.3.4": "AA", "3.3.7": "A",
    "3.3.8": "AA", "4.1.2": "A", "4.1.3": "AA",
}
SEVERITIES = {"Critical", "Major", "Minor"}
ID_PATTERN = re.compile(r"^A11Y-[A-Z0-9]+-\d{2,}$")
CRIT_PATTERN = re.compile(r"\b\d\.\d\.\d{1,2}\b")
COLUMNS = ["ID", "Елемент", "Критерій", "Рівень", "Серйозність", "Доказ", "Рекомендація"]
# Розмиті рекомендації без конкретної зміни
VAGUE = ("покращити доступність", "виправити", "зробити доступним", "improve accessibility", "fix it")


def split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def validate(text: str) -> list[str]:
    errors: list[str] = []
    lines = text.splitlines()
    header_idx = next((i for i, l in enumerate(lines)
                       if l.strip().startswith("|") and split_row(l)[:len(COLUMNS)] == COLUMNS), None)
    if header_idx is None:
        return [f"Не знайдено таблицю знахідок із заголовком: {' | '.join(COLUMNS)}"]
    rows = []
    for l in lines[header_idx + 2:]:
        if not l.strip().startswith("|"):
            break
        rows.append(split_row(l))
    if not rows:
        return ["Таблиця знахідок порожня"]
    seen: set[str] = set()
    for n, row in enumerate(rows, start=1):
        if len(row) < len(COLUMNS):
            errors.append(f"Знахідка {n}: очікувано {len(COLUMNS)} стовпців, отримано {len(row)}")
            continue
        fid, _elem, crit, level, sev, evidence, rec = row[:7]
        if not ID_PATTERN.match(fid):
            errors.append(f"Знахідка {n}: ID '{fid}' не відповідає формату A11Y-<КОД>-<NN>")
        if fid in seen:
            errors.append(f"Знахідка {n}: ID '{fid}' повторюється")
        seen.add(fid)
        nums = CRIT_PATTERN.findall(crit)
        if len(nums) != 1:
            errors.append(f"Знахідка {fid}: має бути рівно один критерій X.Y.Z, знайдено {nums or 'жодного'}")
        else:
            num = nums[0]
            if num == "4.1.1":
                errors.append(f"Знахідка {fid}: 4.1.1 Parsing вилучено з WCAG 2.2")
            elif num not in CRITERIA:
                errors.append(f"Знахідка {fid}: {num} не є критерієм WCAG 2.2 рівня A/AA")
            elif CRITERIA[num] != level:
                errors.append(f"Знахідка {fid}: рівень {num} — {CRITERIA[num]}, а вказано '{level}'")
        if sev not in SEVERITIES:
            errors.append(f"Знахідка {fid}: серйозність '{sev}' не з переліку {sorted(SEVERITIES)}")
        if not evidence:
            errors.append(f"Знахідка {fid}: порожній доказ")
        if not rec or any(v in rec.lower() for v in VAGUE) and len(rec) < 40:
            errors.append(f"Знахідка {fid}: рекомендація порожня або розмита: '{rec}'")
    return errors


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Використання: python scripts/validate_report.py <report.md>")
        sys.exit(2)
    try:
        with open(sys.argv[1], encoding="utf-8") as f:
            content = f.read()
    except (OSError, UnicodeDecodeError) as exc:
        print(f"Не вдалося прочитати {sys.argv[1]}: {exc}")
        sys.exit(2)
    problems = validate(content)
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("OK")
