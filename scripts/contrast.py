"""Обчислює коефіцієнт контрасту двох кольорів за формулою WCAG 2.2.

Використання: python scripts/contrast.py <колір1> <колір2> [--large]
Кольори у форматі HEX: #RRGGBB, RRGGBB або #RGB.
--large: текст великий (>= 18 pt або >= 14 pt жирний), поріг 3:1 замість 4.5:1.
Код завершення: 0 - поріг AA виконано, 1 - не виконано, 2 - помилка вхідних даних.
"""
import re
import sys

# Пороги критеріїв 1.4.3 (текст) і 1.4.11 (нетекстові елементи, великий текст)
AA_NORMAL = 4.5
AA_LARGE = 3.0


def parse_hex(value: str) -> tuple[int, int, int]:
    """Перетворює HEX-рядок на кортеж (R, G, B) 0-255."""
    v = value.strip().lstrip("#")
    if re.fullmatch(r"[0-9a-fA-F]{3}", v):
        v = "".join(ch * 2 for ch in v)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", v):
        raise ValueError(f"некоректний колір: {value}")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def relative_luminance(rgb: tuple[int, int, int]) -> float:
    """Відносна яскравість за визначенням WCAG (sRGB)."""
    channels = []
    for c in rgb:
        s = c / 255
        channels.append(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4)
    r, g, b = channels
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = sorted((relative_luminance(parse_hex(c1)), relative_luminance(parse_hex(c2))), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--large"]
    large = "--large" in sys.argv
    if len(args) != 2:
        print("Використання: python scripts/contrast.py <колір1> <колір2> [--large]")
        sys.exit(2)
    try:
        ratio = contrast_ratio(args[0], args[1])
    except ValueError as exc:
        print(f"Помилка: {exc}")
        sys.exit(2)
    threshold = AA_LARGE if large else AA_NORMAL
    verdict = "PASS" if ratio >= threshold else "FAIL"
    # WCAG вимагає не округлювати вгору: 4.49 не дорівнює 4.5
    print(f"{ratio:.2f}:1 (поріг AA {threshold}:1) {verdict}")
    sys.exit(0 if verdict == "PASS" else 1)
