"""Generate the LinkedIn and Instagram portfolio graphics.

Design system: deep navy background, emerald and cyan accents, white type.
Everything is drawn from code - no fake screenshots, no invented metrics.
Diagrams are clearly labelled as conceptual where they are not photographs.

Run from the repository root:
    python scripts/generate_social_graphics.py

Outputs:
    screenshots/LinkedIn/01-project-cover.png ... 07-project-results-and-future-scope.png
    screenshots/Instagram/01-project-introduction.png ... 05-complete-project-showcase.png
    assets/social-media/graphics-manifest.json
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_DIR = Path("C:/Windows/Fonts")
LINKEDIN_DIR = ROOT / "screenshots/LinkedIn"
INSTAGRAM_DIR = ROOT / "screenshots/Instagram"
MANIFEST = ROOT / "assets/social-media/graphics-manifest.json"

GITHUB_URL = (
    "https://github.com/Deepshikhakumari25/"
    "AI-Enabled-Smart-Agriculture-Monitoring-and-Predictive-Irrigation-System"
)

EVIDENCE = ROOT / "screenshots"

NAVY = (10, 24, 39)
NAVY_2 = (14, 36, 54)
CARD = (20, 44, 66)
CARD_2 = (16, 38, 58)
BORDER = (44, 76, 100)
EMERALD = (16, 185, 129)
EMERALD_DARK = (6, 140, 100)
CYAN = (34, 211, 238)
WHITE = (244, 250, 253)
MUTED = (156, 178, 197)
AMBER = (245, 176, 65)
RED = (239, 112, 112)

FONTS = {
    "regular": FONT_DIR / "segoeui.ttf",
    "bold": FONT_DIR / "segoeuib.ttf",
    "semibold": FONT_DIR / "seguisb.ttf",
    "mono": FONT_DIR / "consola.ttf",
    "mono_bold": FONT_DIR / "consolab.ttf",
}

_font_cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
ISSUES: list[str] = []


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, size)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(str(FONTS[kind]), size)
    return _font_cache[key]


def lerp(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))  # type: ignore[return-value]


def text_width(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont) -> float:
    return draw.textlength(text, font=f)


def wrap(draw: ImageDraw.ImageDraw, text: str, f: ImageFont.FreeTypeFont, max_width: float) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if text_width(draw, candidate, f) <= max_width or not current:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


class AuditDraw:
    """ImageDraw proxy that records text bounding boxes to detect overlap."""

    def __init__(self, draw: ImageDraw.ImageDraw, canvas: "Canvas") -> None:
        self._draw = draw
        self._canvas = canvas

    def __getattr__(self, name: str):
        return getattr(self._draw, name)

    def text(self, xy, text, *args, **kwargs):
        font_obj = kwargs.get("font")
        try:
            bbox = self._draw.textbbox(xy, text, font=font_obj)
        except Exception:  # noqa: BLE001 - audit must never break rendering
            bbox = None
        if bbox and text.strip():
            x1, y1, x2, y2 = bbox
            if x1 < 0 or y1 < 0 or x2 > self._canvas.w or y2 > self._canvas.h:
                ISSUES.append(f"{self._canvas.name}: text outside canvas: {text[:36]!r}")
            for previous_text, previous in self._canvas.text_boxes:
                ix1, iy1 = max(x1, previous[0]), max(y1, previous[1])
                ix2, iy2 = min(x2, previous[2]), min(y2, previous[3])
                if ix2 > ix1 and iy2 > iy1:
                    intersection = (ix2 - ix1) * (iy2 - iy1)
                    smallest = min(
                        (x2 - x1) * (y2 - y1),
                        (previous[2] - previous[0]) * (previous[3] - previous[1]),
                    )
                    if smallest > 0 and intersection / smallest > 0.25:
                        ISSUES.append(
                            f"{self._canvas.name}: text overlap {text[:24]!r} "
                            f"with {previous_text[:24]!r}"
                        )
            self._canvas.text_boxes.append((text, bbox))
        return self._draw.text(xy, text, *args, **kwargs)


class Canvas:
    def __init__(self, width: int, height: int, name: str) -> None:
        self.w = width
        self.h = height
        self.name = name
        self.text_boxes: list[tuple[str, tuple[int, int, int, int]]] = []
        self.img = Image.new("RGB", (width, height), NAVY)
        self.draw = ImageDraw.Draw(self.img)
        self._background()
        self.draw = AuditDraw(ImageDraw.Draw(self.img), self)

    def _background(self) -> None:
        draw = self.draw
        for y in range(self.h):
            draw.line([(0, y), (self.w, y)], fill=lerp(NAVY, NAVY_2, y / self.h))
        overlay = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        od = ImageDraw.Draw(overlay)
        od.ellipse(
            [self.w - 360, -220, self.w + 240, 380], fill=(16, 185, 129, 16)
        )
        od.ellipse([-260, self.h - 340, 220, self.h + 160], fill=(34, 211, 238, 12))
        for x in range(0, self.w, 44):
            for y in range(0, self.h, 44):
                od.point((x, y), fill=(120, 170, 200, 18))
        self.img = Image.alpha_composite(self.img.convert("RGBA"), overlay).convert("RGB")

    # -- primitives -------------------------------------------------------
    def pill(self, x: int, y: int, label: str, size: int = 14) -> int:
        f = font("bold", size)
        width = int(text_width(self.draw, label, f)) + 30
        height = size + 18
        self.draw.rounded_rectangle(
            [x, y, x + width, y + height], radius=height // 2, fill=EMERALD
        )
        self.draw.text(
            (x + 15, y + (height - size) // 2 - 1), label, font=f, fill=NAVY
        )
        return height

    def section(self, x: int, y: int, label: str, color: tuple[int, int, int] = EMERALD) -> None:
        f = font("bold", 15)
        self.draw.text((x, y), label.upper(), font=f, fill=color)

    def title(self, x: int, y: int, text: str, max_width: float, size: int = 46,
              max_lines: int = 3, color: tuple[int, int, int] = WHITE) -> int:
        chosen = size
        while chosen > 24:
            f = font("bold", chosen)
            lines = wrap(self.draw, text, f, max_width)
            if len(lines) <= max_lines:
                break
            chosen -= 2
        else:
            ISSUES.append(f"{self.name}: title did not fit: {text[:40]}")
        f = font("bold", chosen)
        lines = wrap(self.draw, text, f, max_width)
        line_height = int(chosen * 1.16)
        for index, line in enumerate(lines[:max_lines]):
            self.draw.text((x, y + index * line_height), line, font=f, fill=color)
        return y + len(lines[:max_lines]) * line_height

    def paragraph(self, x: int, y: int, text: str, max_width: float, size: int = 18,
                  color: tuple[int, int, int] = MUTED, max_lines: int = 4,
                  bold: bool = False) -> int:
        chosen = size
        while chosen > 11:
            f = font("bold" if bold else "regular", chosen)
            lines = wrap(self.draw, text, f, max_width)
            if len(lines) <= max_lines:
                break
            chosen -= 1
        else:
            ISSUES.append(f"{self.name}: paragraph overflow: {text[:40]}")
        f = font("bold" if bold else "regular", chosen)
        lines = wrap(self.draw, text, f, max_width)[:max_lines]
        line_height = int(chosen * 1.45)
        for index, line in enumerate(lines):
            self.draw.text((x, y + index * line_height), line, font=f, fill=color)
        return y + len(lines) * line_height

    def bullets(self, x: int, y: int, items: list[str], max_width: float, size: int = 17,
                color: tuple[int, int, int] = WHITE, gap: int = 10,
                marker_color: tuple[int, int, int] = EMERALD) -> int:
        f = font("regular", size)
        line_height = int(size * 1.4)
        for item in items:
            self.draw.rounded_rectangle(
                [x, y + 6, x + 7, y + 13], radius=2, fill=marker_color
            )
            lines = wrap(self.draw, item, f, max_width - 22)
            if len(lines) > 3:
                ISSUES.append(f"{self.name}: bullet too long: {item[:30]}")
            for index, line in enumerate(lines[:3]):
                self.draw.text((x + 20, y + index * line_height), line, font=f, fill=color)
            y += len(lines[:3]) * line_height + gap
        return y

    def card(self, box: tuple[int, int, int, int], title: str | None = None,
             accent: tuple[int, int, int] = EMERALD, fill: tuple[int, int, int] = CARD,
             radius: int = 18) -> None:
        self.draw.rounded_rectangle(box, radius=radius, fill=fill, outline=BORDER, width=1)
        x1, y1, x2, y2 = box
        self.draw.rounded_rectangle([x1, y1, x1 + 5, y2], radius=2, fill=accent)
        if title:
            f = font("bold", 17)
            self.draw.text((x1 + 24, y1 + 18), title, font=f, fill=WHITE)

    def metric(self, x: int, y: int, value: str, label: str, width: int = 180,
               accent: tuple[int, int, int] = EMERALD) -> None:
        f_value = font("bold", 36)
        f_label = font("regular", 13)
        self.draw.text((x, y), value, font=f_value, fill=accent)
        lines = wrap(self.draw, label, f_label, width)
        for index, line in enumerate(lines[:2]):
            self.draw.text((x, y + 46 + index * 17), line, font=f_label, fill=MUTED)

    def chip(self, x: int, y: int, label: str, size: int = 14, filled: bool = False,
             accent: tuple[int, int, int] = EMERALD) -> int:
        f = font("semibold", size)
        width = int(text_width(self.draw, label, f)) + 22
        height = size + 16
        if filled:
            self.draw.rounded_rectangle([x, y, x + width, y + height], radius=height // 2,
                                        fill=accent)
            self.draw.text((x + 11, y + (height - size) // 2 - 1), label, font=f, fill=NAVY)
        else:
            self.draw.rounded_rectangle([x, y, x + width, y + height], radius=height // 2,
                                        outline=BORDER, fill=CARD_2)
            self.draw.text((x + 11, y + (height - size) // 2 - 1), label, font=f, fill=WHITE)
        return width

    def chip_flow(self, x: int, y: int, labels: list[str], max_x: int, size: int = 14,
                  gap: int = 8, filled: bool = False) -> int:
        cx, cy = x, y
        height = size + 16
        for label in labels:
            f = font("semibold", size)
            width = int(text_width(self.draw, label, f)) + 22
            if cx + width > max_x:
                cx = x
                cy += height + gap
            self.chip(cx, cy, label, size=size, filled=filled)
            cx += width + gap
        return cy + height

    def node(self, box: tuple[int, int, int, int], title: str, subtitle: str,
             accent: tuple[int, int, int] = EMERALD, title_size: int = 15) -> None:
        self.draw.rounded_rectangle(box, radius=12, fill=CARD, outline=BORDER, width=1)
        x1, y1, x2, y2 = box
        self.draw.rounded_rectangle([x1, y1, x2, y1 + 4], radius=2, fill=accent)
        f_title = font("bold", title_size)
        f_sub = font("regular", 12)
        title_lines = wrap(self.draw, title, f_title, x2 - x1 - 20)
        sub_lines = wrap(self.draw, subtitle, f_sub, x2 - x1 - 20)
        total = len(title_lines) * (title_size + 4) + len(sub_lines) * 17
        ty = y1 + (y2 - y1 - total) // 2
        for line in title_lines[:2]:
            self.draw.text((x1 + 10, ty), line, font=f_title, fill=WHITE)
            ty += title_size + 4
        for line in sub_lines[:3]:
            self.draw.text((x1 + 10, ty), line, font=f_sub, fill=MUTED)
            ty += 17

    def paste_image(self, path: Path, box: tuple[int, int, int, int], radius: int = 10,
                    caption: str | None = None, tag: str | None = None) -> None:
        """Place a real screenshot with aspect ratio preserved (never stretched)."""
        x1, y1, x2, y2 = box
        if caption:
            y2 -= 38
        img = Image.open(path).convert("RGB")
        scale = min((x2 - x1) / img.width, (y2 - y1) / img.height)
        new = img.resize(
            (max(1, int(img.width * scale)), max(1, int(img.height * scale))),
            Image.Resampling.LANCZOS,
        )
        mask = Image.new("L", new.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            [0, 0, new.width - 1, new.height - 1], radius=radius, fill=255
        )
        px = x1 + (x2 - x1 - new.width) // 2
        py = y1 + (y2 - y1 - new.height) // 2
        self.img.paste(new, (px, py), mask)
        self.draw.rounded_rectangle(
            [px - 1, py - 1, px + new.width, py + new.height],
            radius=radius + 1,
            outline=BORDER,
            width=1,
        )
        if tag:
            f_tag = font("bold", 11)
            tw = text_width(self.draw, tag, f_tag) + 16
            self.draw.rounded_rectangle(
                [px + 8, py + 8, px + 8 + tw, py + 29], radius=5, fill=NAVY
            )
            self.draw.text((px + 16, py + 12), tag, font=f_tag, fill=CYAN)
        if caption:
            f = font("regular", 12)
            lines = wrap(self.draw, caption, f, x2 - x1)
            for index, line in enumerate(lines[:2]):
                self.draw.text((x1, y2 + 10 + index * 16), line, font=f, fill=MUTED)

    def arrow(self, start: tuple[int, int], end: tuple[int, int],
              color: tuple[int, int, int] = EMERALD, width: int = 2) -> None:
        self.draw.line([start, end], fill=color, width=width)
        x1, y1 = start
        x2, y2 = end
        if abs(x2 - x1) >= abs(y2 - y1):
            direction = 1 if x2 > x1 else -1
            self.draw.polygon(
                [(x2, y2), (x2 - direction * 9, y2 - 5), (x2 - direction * 9, y2 + 5)],
                fill=color,
            )
        else:
            direction = 1 if y2 > y1 else -1
            self.draw.polygon(
                [(x2, y2), (x2 - 5, y2 - direction * 9), (x2 + 5, y2 - direction * 9)],
                fill=color,
            )

    def footer(self, margin: int) -> None:
        y = self.h - 44
        self.draw.line([(margin, y - 12), (self.w - margin, y - 12)], fill=BORDER, width=1)
        f = font("mono", 13)
        width = text_width(self.draw, GITHUB_URL, f)
        author = "Deepshikha Pankaj"
        f_author = font("regular", 12)
        author_width = text_width(self.draw, author, f_author)
        reserved = author_width + 24 if self.w > 1100 else 0
        if width > self.w - 2 * margin - reserved:
            ISSUES.append(f"{self.name}: GitHub URL too wide ({width:.0f}px)")
        self.draw.text((margin, y), GITHUB_URL, font=f, fill=MUTED)
        if reserved:
            self.draw.text(
                (self.w - margin - author_width, y + 1), author, font=f_author, fill=EMERALD
            )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.img.save(path, "PNG", optimize=True)
        print(f"saved {path.relative_to(ROOT)} ({self.w}x{self.h})")


# ---------------------------------------------------------------------------
# Shared content helpers
# ---------------------------------------------------------------------------
THRESHOLDS = [
    ("Soil moisture", "below 30 %", "above 65 %", "%"),
    ("Temperature", "above 32 °C", "below 28 °C", "°C"),
    ("Light", "below 300 lux", "above 500 lux", "lux"),
]


def threshold_rows(c: Canvas, x: int, y: int, width: int, row_height: int = 40) -> int:
    f_head = font("bold", 14)
    f = font("regular", 14)
    c.draw.text((x, y), "PARAMETER", font=f_head, fill=EMERALD)
    c.draw.text((x + int(width * 0.36), y), "ON", font=f_head, fill=EMERALD)
    c.draw.text((x + int(width * 0.64), y), "OFF", font=f_head, fill=EMERALD)
    y += 26
    c.draw.line([(x, y), (x + width, y)], fill=BORDER, width=1)
    y += 8
    for name, on, off, _unit in THRESHOLDS:
        c.draw.text((x, y + 4), name, font=font("semibold", 15), fill=WHITE)
        c.draw.text((x + int(width * 0.36), y + 4), on, font=f, fill=CYAN)
        c.draw.text((x + int(width * 0.64), y + 4), off, font=f, fill=MUTED)
        y += row_height
        c.draw.line([(x, y - 8), (x + width, y - 8)], fill=(30, 58, 80), width=1)
    return y


def hysteresis_band(c: Canvas, x: int, y: int, width: int, height: int = 12) -> None:
    c.draw.rounded_rectangle([x, y, x + width, y + height], radius=6, fill=(44, 76, 100))
    on_x = x + int(width * 0.30)
    off_x = x + int(width * 0.65)
    c.draw.rounded_rectangle([x, y, off_x, y + height], radius=6, fill=EMERALD_DARK)
    c.draw.rounded_rectangle([x, y, on_x, y + height], radius=6, fill=EMERALD)
    c.draw.line([(on_x, y - 6), (on_x, y + height + 6)], fill=CYAN, width=2)
    c.draw.line([(off_x, y - 6), (off_x, y + height + 6)], fill=CYAN, width=2)
    f = font("semibold", 12)
    c.draw.text((x - 4, y + height + 10), "0 %", font=f, fill=MUTED)
    c.draw.text((on_x - 20, y + height + 10), "30 % ON", font=f, fill=CYAN)
    c.draw.text((off_x - 22, y + height + 10), "65 % OFF", font=f, fill=CYAN)
    c.draw.text((x + width - 30, y + height + 10), "100 %", font=f, fill=MUTED)


# ---------------------------------------------------------------------------
# LinkedIn 1200 x 627
# ---------------------------------------------------------------------------
def linkedin_01_cover(c: Canvas) -> None:
    m = 56
    c.pill(m, 40, "IoT  ·  SMART AGRICULTURE  ·  PORTFOLIO")
    c.title(m, 92, "AI-Enabled IoT Smart Agriculture Monitoring & Predictive Irrigation",
            max_width=720, size=46, max_lines=4)
    c.paragraph(m, 300, "ESP32 virtual hardware · MQTT · FastAPI · PostgreSQL · Node-RED · Grafana",
                max_width=700, size=18, color=MUTED, max_lines=2)
    c.chip_flow(m, 352, ["Wokwi", "ESP32", "MQTT", "FastAPI", "PostgreSQL", "Python", "Grafana"],
                max_x=760, size=14)
    c.draw.line([(m, 432), (m + 220, 432)], fill=EMERALD, width=2)
    c.paragraph(m, 450, "Deepshikha Pankaj  ·  B.Tech AI & Data Science", max_width=700,
                size=19, color=WHITE, max_lines=1, bold=True)
    c.paragraph(m, 486, "github.com/Deepshikhakumari25", max_width=700, size=15,
                color=MUTED, max_lines=1)
    c.draw.text((m, 520),
                "ESP32 build ✓   ·   47 backend tests   ·   5 MQTT integration   ·   3 performance",
                font=font("semibold", 13), fill=MUTED)

    # Conceptual node motif (not a screenshot).
    cx, cy = 950, 300
    c.draw.ellipse([cx - 105, cy - 105, cx + 105, cy + 105], outline=(36, 70, 94), width=2)
    c.draw.ellipse([cx - 70, cy - 70, cx + 70, cy + 70], outline=EMERALD_DARK, width=2)
    c.draw.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=CARD, outline=EMERALD, width=2)
    f = font("bold", 13)
    c.draw.text((cx - 30, cy - 8), "ESP32", font=f, fill=WHITE)
    nodes = [("SOIL", -130, 20), ("TEMP", -60, -125), ("LIGHT", 70, -110), ("PUMP", 115, 60)]
    for label, dx, dy in nodes:
        nx, ny = cx + dx, cy + dy
        c.draw.line([(cx + (dx // 3), cy + (dy // 3)), (nx, ny)], fill=(44, 90, 110), width=1)
        c.draw.ellipse([nx - 5, ny - 5, nx + 5, ny + 5], fill=CYAN)
        c.draw.text((nx + 10, ny - 8), label, font=font("mono", 11), fill=MUTED)
    c.footer(m)


def linkedin_02_problem_solution(c: Canvas) -> None:
    m = 56
    c.pill(m, 36, "PROBLEM  →  SOLUTION")
    c.title(m, 84, "From fixed schedules to data-driven irrigation", max_width=1088, size=40,
            max_lines=2)
    y = 190
    card_h = 320
    left = (m, y, m + 520, y + card_h)
    right = (m + 548, y, m + 1088, y + card_h)
    c.card(left, "THE PROBLEM", accent=AMBER)
    c.bullets(m + 24, y + 64, [
        "Fixed irrigation schedules waste water and ignore actual soil conditions.",
        "No visibility into soil moisture, temperature or light.",
        "Cloud-only control stops working when the link drops.",
        "A pump can run unattended without a runtime limit.",
    ], max_width=472, size=17)
    c.card(right, "THE SOLUTION", accent=EMERALD)
    c.bullets(m + 572, y + 64, [
        "Edge-first ESP32 control that keeps working offline.",
        "MQTT telemetry pipeline with validation and persistence.",
        "Hysteresis rules plus pump safety interlocks.",
        "PostgreSQL history, dashboards and a baseline prediction.",
    ], max_width=472, size=17)
    c.paragraph(m, 520, "Observed simulator sample (SYNTHETIC, not field data): soil 34.3 % · 29.7 °C · 54.6 % RH · 925 lux",
                max_width=1088, size=13, color=CYAN, max_lines=1)
    c.paragraph(m, 542, "Same thresholds on device and backend  ·  failsafe irrigation  ·  documented limits",
                max_width=1088, size=13, color=MUTED, max_lines=1)
    c.footer(m)


def linkedin_03_architecture(c: Canvas) -> None:
    m = 56
    c.pill(m, 36, "SYSTEM ARCHITECTURE")
    c.title(m, 84, "Modular IoT architecture", max_width=1088, size=40, max_lines=1)
    y = 210
    box_w, box_h, gap = 186, 128, 30
    nodes = [
        ("ESP32 node", "Wokwi virtual hardware\nsensors + relays", EMERALD),
        ("MQTT broker", "Mosquitto config\nAedes for dev tests", CYAN),
        ("FastAPI", "validation, REST API\nautomation mirror", EMERALD),
        ("PostgreSQL", "readings, events\nalerts, config", CYAN),
        ("Node-RED + Grafana", "live control\nanalytics", EMERALD),
    ]
    xs = [m + index * (box_w + gap) for index in range(len(nodes))]
    for index, (title, subtitle, accent) in enumerate(nodes):
        c.node((xs[index], y, xs[index] + box_w, y + box_h), title, subtitle, accent=accent)
        if index < len(nodes) - 1:
            c.arrow((xs[index] + box_w + 4, y + box_h // 2), (xs[index + 1] - 6, y + box_h // 2))
    # feedback arrow
    start = (xs[-1] + box_w // 2, y + box_h + 8)
    end = (xs[1] + box_w // 2, y + box_h + 8)
    c.draw.line([start, (start[0], y + box_h + 34), (end[0], y + box_h + 34), end],
                fill=(120, 150, 170), width=2)
    c.arrow((end[0] + 8, y + box_h + 34), (end[0] - 1, y + box_h + 34), color=(120, 150, 170))
    c.draw.text((xs[2] + 20, y + box_h + 22), "control commands", font=font("regular", 13),
                fill=MUTED)
    c.paragraph(m, 430,
                "Simulated: ESP32, sensors and relay indicators (Wokwi).   Real software: broker, "
                "FastAPI, PostgreSQL, Node-RED, Grafana.",
                max_width=1088, size=16, color=MUTED, max_lines=2)
    c.paragraph(m, 486,
                "Telemetry and status flow up; validated commands flow back to the device; "
                "the ESP32 keeps local control if the link is lost.",
                max_width=1088, size=15, color=WHITE, max_lines=2)
    c.draw.text((m, 532),
                "Genuine evidence: FastAPI Swagger capture · Node-RED editor capture · MQTT integration 5/5",
                font=font("regular", 12), fill=CYAN)
    c.draw.text((m, 550),
                "Wokwi and Grafana runtime verification pending",
                font=font("regular", 12), fill=AMBER)
    c.footer(m)


def linkedin_04_hardware(c: Canvas) -> None:
    m = 56
    c.pill(m, 36, "VIRTUAL HARDWARE  ·  WOKWI")
    c.title(m, 84, "ESP32 IoT node in simulation", max_width=1088, size=40, max_lines=1)
    y = 190
    # central board
    board = (m + 380, y, m + 700, y + 190)
    c.card(board, None, accent=EMERALD)
    c.draw.text((board[0] + 24, board[1] + 22), "ESP32 DevKit V1", font=font("bold", 22), fill=WHITE)
    c.draw.text((board[0] + 24, board[1] + 54), "Wokwi virtual board", font=font("regular", 14), fill=MUTED)
    c.chip_flow(board[0] + 24, board[1] + 88, ["WiFi", "MQTT", "local rules"], max_x=board[2] - 20, size=12)
    c.draw.text((board[0] + 24, board[1] + 140), "relay indicators: LEDs", font=font("mono", 12), fill=CYAN)

    sensors = [
        ("Soil moisture", "GPIO34  ·  ADC", "capacitive probe"),
        ("DHT22", "GPIO4  ·  digital", "temperature + humidity"),
        ("LDR", "GPIO35  ·  ADC", "light estimate"),
    ]
    for index, (title, pin, note) in enumerate(sensors):
        box = (m, y + index * 68, m + 330, y + index * 68 + 56)
        c.node(box, title, f"{pin}  ·  {note}", accent=CYAN, title_size=15)
        c.arrow((box[2] + 6, box[1] + 28), (board[0] - 6, board[1] + 95))

    relays = [
        ("Pump relay", "GPIO25", "irrigation"),
        ("Fan relay", "GPIO26", "cooling"),
        ("Grow light", "GPIO27", "lighting"),
    ]
    for index, (title, pin, note) in enumerate(relays):
        box = (m + 750, y + index * 68, m + 1088, y + index * 68 + 56)
        c.node(box, title, f"{pin}  ·  {note}", accent=EMERALD, title_size=15)
        c.arrow((board[2] + 6, board[1] + 95), (box[0] - 6, box[1] + 28))

    c.draw.text((m, 424), "Input-only pins 34/35 are used for analog sensors  ·  relays are simulated with LEDs",
                font=font("regular", 13), fill=MUTED)
    c.paragraph(m, 450,
                "WOKWI SIMULATION NOT EXECUTED - no CLI/account token in this environment.",
                max_width=1088, size=15, color=AMBER, max_lines=1, bold=True)
    c.paragraph(m, 478,
                "ESP32 firmware build: SUCCESS  ·  RAM 14.5 %  ·  Flash 61.7 %.",
                max_width=1088, size=14, color=EMERALD, max_lines=1)
    c.footer(m)


def linkedin_05_mqtt_backend_dashboard(c: Canvas) -> None:
    m = 56
    c.pill(m, 30, "MQTT  ·  BACKEND  ·  DASHBOARD")
    c.title(m, 74, "MQTT to backend, verified", max_width=1088, size=40, max_lines=1)
    y = 150

    c.card((m, y, m + 500, y + 168), "MQTT topics")
    topics = ["telemetry", "status", "control", "actuators", "alerts"]
    for index, topic in enumerate(topics):
        c.draw.text((m + 20, y + 50 + index * 22), f"farm/node1/{topic}",
                    font=font("mono", 12), fill=CYAN if index in (0, 1) else EMERALD)

    c.card((m, y + 184, m + 500, y + 342), "FastAPI backend")
    c.bullets(m + 20, y + 214, [
        "Pydantic validation",
        "SQLAlchemy 2 + Alembic",
        "Ingestion worker",
        "Automation mirror + alerts",
        "11 REST operations",
    ], max_width=460, size=14, gap=3)

    c.draw.text((m, y + 356), "Grafana: 8 dashboards defined · runtime not verified",
                font=font("regular", 13), fill=AMBER)

    c.paste_image(
        EVIDENCE / "Node-RED/node-red-editor-mqtt-nodes.png",
        (m + 524, y, m + 1088, 520),
        caption=(
            "Node-RED 4.1.20 editor - flow deployed and MQTT inputs connected. "
            "Dashboard client rendering was not verified."
        ),
        tag="GENUINE SCREENSHOT",
    )
    c.footer(m)


def linkedin_06_irrigation_analytics(c: Canvas) -> None:
    m = 56
    c.pill(m, 36, "AUTOMATION  ·  ANALYTICS")
    c.title(m, 84, "Smart irrigation with guard rails", max_width=1088, size=40, max_lines=1)
    y = 175
    left_w = 440
    c.card((m, y, m + left_w, y + 330), "Thresholds + hysteresis")
    threshold_rows(c, m + 24, y + 60, left_w - 48, row_height=36)
    hysteresis_band(c, m + 24, y + 250, left_w - 48)

    mid_x = m + left_w + 24
    mid_w = 300
    c.card((mid_x, y, mid_x + mid_w, y + 330), "Safety interlocks")
    c.bullets(mid_x + 22, y + 58, [
        "Max pump runtime 300 s",
        "Cooldown 120 s",
        "Invalid soil → pump off",
        "Tank low → pump blocked",
        "Emergency stop latched",
        "Manual expires after MQTT loss",
    ], max_width=mid_w - 44, size=15, gap=8)

    right_x = mid_x + mid_w + 24
    right_w = m + 1088 - right_x
    c.card((right_x, y, right_x + right_w, y + 330), "Baseline prediction")
    c.draw.text((right_x + 22, y + 52), "ACTUAL API OUTPUT · demo data",
                font=font("bold", 11), fill=CYAN)
    rows = [
        ("decline rate", "0.344 %/h"),
        ("hours to irrigation", "76.4 h"),
        ("recommended pump", "261 s"),
        ("estimated water", "17.4 L"),
    ]
    for index, (label, value) in enumerate(rows):
        ry = y + 84 + index * 42
        c.draw.text((right_x + 22, ry), label, font=font("regular", 13), fill=MUTED)
        c.draw.text(
            (right_x + right_w - 22 - text_width(c.draw, value, font("bold", 16)), ry - 2),
            value, font=font("bold", 16), fill=EMERALD,
        )
    c.draw.text((right_x + 22, y + 258), "ESTIMATE - not a validated",
                font=font("semibold", 12), fill=AMBER)
    c.draw.text((right_x + 22, y + 276), "agronomic model", font=font("semibold", 12), fill=AMBER)
    c.draw.text((right_x + 22, y + 300), "Grafana runtime not verified",
                font=font("regular", 11), fill=MUTED)
    c.footer(m)


def linkedin_07_results_future(c: Canvas) -> None:
    m = 56
    c.pill(m, 24, "RESULTS  ·  NEXT STEPS")
    c.title(m, 64, "Verified results and future scope", max_width=1088, size=38, max_lines=1)
    y = 140
    metrics = [
        ("47", "backend tests passed"),
        ("5", "MQTT integration tests"),
        ("3", "performance tests"),
        ("✓", "ESP32 firmware build"),
    ]
    for index, (value, label) in enumerate(metrics):
        x = m + index * 272
        c.card((x, y, x + 248, y + 90), None)
        c.metric(x + 22, y + 8, value, label, width=200, accent=EMERALD if value != "3" else CYAN)
    c.paragraph(
        m, y + 98,
        "Recorded on the development machine. Wokwi, Grafana and Node-RED runtimes were not verified; "
        "MQTT tests used Aedes, not Mosquitto.",
        max_width=1088, size=13, color=MUTED, max_lines=1,
    )

    c.paste_image(
        EVIDENCE / "Backend-API/swagger-ui-endpoints-crop.png",
        (m, 268, m + 520, 470),
        caption="Genuine FastAPI Swagger UI capture - screenshots/Backend-API/",
        tag="GENUINE SCREENSHOT",
    )

    c.section(m + 544, 268, "Future scope")
    c.chip_flow(m + 544, 296, [
        "Multi-zone irrigation", "LoRaWAN", "Solar power", "pH / EC sensing",
        "Tank-level monitoring", "TinyML crop health", "Weather-aware irrigation",
        "Auth + TLS",
    ], max_x=m + 1088, size=13)
    c.paragraph(m + 544, 430, "Portfolio project  ·  virtual hardware  ·  open source (MIT)",
                max_width=544, size=13, color=WHITE, max_lines=2)
    c.footer(m)


# ---------------------------------------------------------------------------
# Instagram 1080 x 1350
# ---------------------------------------------------------------------------
def instagram_01_intro(c: Canvas) -> None:
    m = 72
    c.pill(m, 80, "IoT  ·  AI  ·  SMART AGRICULTURE")
    y = c.title(m, 150, "Smart Agriculture Monitoring & Predictive Irrigation", max_width=936,
                size=62, max_lines=4)
    c.paragraph(m, y + 24,
                "An ESP32 IoT platform that watches soil and climate, automates irrigation "
                "safely and estimates what comes next.",
                max_width=900, size=24, color=MUTED, max_lines=4)
    y += 180
    c.chip_flow(m, y, ["ESP32", "Wokwi", "MQTT", "FastAPI", "PostgreSQL", "Node-RED", "Grafana"],
                max_x=m + 936, size=17)
    y += 150
    # motif: plant / signal
    cx = 540
    c.draw.line([(cx, 1010), (cx, 780)], fill=EMERALD, width=4)
    for side in (-1, 1):
        c.draw.arc([cx + side * 90 - 90, 820, cx + side * 90 + 90, 960],
                   start=0 if side > 0 else 180, end=180 if side > 0 else 360,
                   fill=EMERALD_DARK, width=4)
    for radius in (60, 110, 160):
        c.draw.arc([cx - radius, 800 - radius, cx + radius, 800 + radius], start=200, end=340,
                   fill=(36, 70, 94), width=2)
    c.draw.text((m, 1060), "Wokwi project ready · simulation not executed here",
                font=font("semibold", 16), fill=AMBER)
    c.draw.text((m, 1100), "Deepshikha Pankaj", font=font("bold", 26), fill=WHITE)
    c.draw.text((m, 1136), "B.Tech - Artificial Intelligence & Data Science",
                font=font("regular", 18), fill=MUTED)
    c.footer(m)


def instagram_02_sensors(c: Canvas) -> None:
    m = 72
    c.pill(m, 80, "SMART SENSOR MONITORING")
    c.title(m, 140, "What the node measures", max_width=936, size=56, max_lines=2)
    c.paragraph(m, 268, "Four signals, one ESP32 node, every 5 seconds.",
                max_width=900, size=22, color=MUTED, max_lines=2)
    cards = [
        ("SOIL", "Soil moisture", "GPIO34 · 0-100 %", "sim sample 34.3 % · median ADC filter"),
        ("TEMP", "Temperature", "DHT22 · GPIO4", "sim sample 29.7 °C · range -40..80 °C"),
        ("HUMID", "Humidity", "DHT22 · GPIO4", "sim sample 54.6 % · validated 0-100 %"),
        ("LIGHT", "Light intensity", "LDR · GPIO35", "sim sample 925 lux · calibration required"),
    ]
    y = 380
    for tag, title, pin, note in cards:
        c.card((m, y, m + 936, y + 150), None)
        c.draw.text((m + 28, y + 24), tag, font=font("bold", 15), fill=EMERALD)
        c.draw.text((m + 28, y + 52), title, font=font("bold", 28), fill=WHITE)
        c.draw.text((m + 28, y + 94), pin, font=font("mono", 17), fill=CYAN)
        c.draw.text((m + 28, y + 120), note, font=font("regular", 15), fill=MUTED)
        y += 174
    c.paragraph(m, 1090, "Simulator sample values - SYNTHETIC, not field measurements.",
                max_width=900, size=16, color=CYAN, max_lines=1)
    c.paragraph(m, 1122, "Invalid readings are flagged in telemetry and force the pump off.",
                max_width=900, size=16, color=AMBER, max_lines=2)
    c.footer(m)


def instagram_03_architecture(c: Canvas) -> None:
    m = 72
    c.pill(m, 80, "IOT SYSTEM ARCHITECTURE")
    c.title(m, 140, "How data moves", max_width=936, size=56, max_lines=1)
    nodes = [
        ("Sensors (virtual)", "soil · DHT22 · LDR", CYAN),
        ("ESP32 firmware", "local rules · pump safety", EMERALD),
        ("MQTT broker", "Mosquitto config · Aedes dev", CYAN),
        ("FastAPI backend", "validation · REST · alerts", EMERALD),
        ("PostgreSQL", "readings · events · config", CYAN),
        ("Node-RED + Grafana", "live control · analytics", EMERALD),
    ]
    y = 250
    box_h = 96
    for index, (title, subtitle, accent) in enumerate(nodes):
        c.node((m + 120, y, m + 816, y + box_h), title, subtitle, accent=accent, title_size=22)
        if index < len(nodes) - 1:
            c.arrow((540, y + box_h + 4), (540, y + box_h + 34))
        y += box_h + 38
    c.draw.rounded_rectangle([m, 236, m + 100, 268], radius=8, fill=EMERALD)
    c.draw.text((m + 12, 243), "VIRTUAL", font=font("bold", 12), fill=NAVY)
    c.draw.rounded_rectangle([m, 560, m + 100, 592], radius=8, fill=CYAN)
    c.draw.text((m + 14, 567), "SOFTWARE", font=font("bold", 11), fill=NAVY)
    c.paragraph(m, 1050, "Pin map: soil GPIO34 · DHT22 GPIO4 · LDR GPIO35 · pump GPIO25 · fan GPIO26 · light GPIO27",
                max_width=900, size=15, color=CYAN, max_lines=2)
    c.paragraph(m, 1110, "The same JSON contract runs from the Wokwi node to the dashboards.",
                max_width=900, size=17, color=MUTED, max_lines=2)
    c.footer(m)


def instagram_04_predictive(c: Canvas) -> None:
    m = 72
    c.pill(m, 80, "PREDICTIVE IRRIGATION")
    c.title(m, 140, "Automation with safety guards", max_width=936, size=56, max_lines=2)
    y = 300
    c.card((m, y, m + 936, y + 210), "Hysteresis thresholds")
    threshold_rows(c, m + 28, y + 56, 880, row_height=42)
    hysteresis_band(c, m + 28, y + 172, 880)

    y += 240
    c.card((m, y, m + 936, y + 260), "Safety interlocks")
    c.bullets(m + 28, y + 56, [
        "Pump maximum runtime 300 s, then 120 s cooldown",
        "Invalid soil reading forces the pump off",
        "Low tank level blocks the pump (extension)",
        "Emergency stop is latched",
    ], max_width=860, size=19, gap=12)

    # Genuine Node-RED editor capture + honest Grafana status.
    c.paste_image(
        EVIDENCE / "Node-RED/node-red-editor-mqtt-nodes.png",
        (m, 830, m + 520, 1210),
        caption=(
            "Node-RED editor - flow deployed with live MQTT inputs. "
            "Dashboard client rendering not verified."
        ),
        tag="GENUINE SCREENSHOT",
    )

    c.card((m + 544, 830, m + 936, 1210), None, accent=AMBER)
    f_tag = font("bold", 11)
    tag = "NOT RUNTIME-VERIFIED"
    tw = text_width(c.draw, tag, f_tag) + 16
    c.draw.rounded_rectangle([m + 564, 850, m + 564 + tw, 871], radius=5, fill=AMBER)
    c.draw.text((m + 572, 854), tag, font=f_tag, fill=NAVY)
    c.draw.text((m + 564, 886), "Grafana analytics", font=font("bold", 20), fill=WHITE)
    dashboards = [
        "Agriculture Overview",
        "Soil Moisture Trend",
        "Temperature & Humidity",
        "Pump State Timeline",
        "Irrigation History",
        "Estimated Water Usage",
        "Device Health",
        "Alerts & Events",
    ]
    for index, name in enumerate(dashboards):
        c.draw.rounded_rectangle([m + 564, 928 + index * 25 + 5, m + 571, 928 + index * 25 + 12],
                                 radius=2, fill=CYAN)
        c.draw.text((m + 584, 928 + index * 25), name, font=font("regular", 13), fill=WHITE)
    c.draw.text((m + 564, 1140), "Runtime not verified", font=font("semibold", 14), fill=AMBER)
    c.draw.text((m + 564, 1164), "27 SQL queries validated against", font=font("regular", 12),
                fill=MUTED)
    c.draw.text((m + 564, 1182), "the ORM schema (static check).", font=font("regular", 12),
                fill=MUTED)

    c.paragraph(m, 1228, "Water use = assumed flow rate × pump runtime.", max_width=900,
                size=16, color=MUTED, max_lines=1)
    c.footer(m)


def instagram_05_showcase(c: Canvas) -> None:
    m = 72
    c.pill(m, 80, "COMPLETE PROJECT SHOWCASE")
    c.title(m, 140, "AI-Enabled Smart Agriculture", max_width=936, size=58, max_lines=2)
    c.paragraph(m, 282, "IoT monitoring · MQTT telemetry · automated irrigation · predictive baseline",
                max_width=900, size=20, color=MUTED, max_lines=2)

    c.section(m, 370, "Technology stack")
    c.chip_flow(m, 402, ["ESP32", "Arduino C++", "PlatformIO", "Wokwi", "MQTT", "Mosquitto",
                        "Aedes (dev)", "Python", "FastAPI", "PostgreSQL", "SQLAlchemy",
                        "Node-RED", "Grafana", "scikit-learn", "Docker Compose", "Pytest"],
                max_x=m + 936, size=15)

    c.section(m, 620, "Recorded results")
    metrics = [("47", "backend tests"), ("5", "MQTT integration"), ("3", "performance"), ("✓", "ESP32 build")]
    for index, (value, label) in enumerate(metrics):
        x = m + index * 236
        c.card((x, 652, x + 212, 760), None)
        c.metric(x + 18, 668, value, label, width=180, accent=EMERALD if value != "3" else CYAN)

    c.section(m, 800, "Honest limitations", color=AMBER)
    c.bullets(m, 832, [
        "Virtual hardware only - no physical deployment",
        "Wokwi, Grafana, Node-RED and Docker runtimes not verified",
        "MQTT tests used Aedes, not Mosquitto",
        "Prediction is a baseline; water use is estimated",
    ], max_width=900, size=17, gap=8, marker_color=AMBER)

    c.section(m, 1040, "Future scope")
    c.chip_flow(m, 1072, ["Multi-zone", "LoRaWAN", "Solar", "pH / EC", "Tank level", "TinyML",
                         "Weather-aware", "Auth + TLS"],
                max_x=m + 936, size=14)

    c.draw.text((m, 980), "Genuine captures in repo: FastAPI Swagger UI · Node-RED editor",
                font=font("regular", 14), fill=CYAN)

    c.draw.text((m, 1180), "Deepshikha Pankaj", font=font("bold", 24), fill=WHITE)
    c.draw.text((m, 1212), "B.Tech - Artificial Intelligence & Data Science",
                font=font("regular", 17), fill=MUTED)
    c.footer(m)


# ---------------------------------------------------------------------------
# Standalone architecture diagram (conceptual, not an application screenshot)
# ---------------------------------------------------------------------------
def architecture_diagram(c: Canvas) -> None:
    m = 72
    c.pill(m, 48, "PROJECT ARCHITECTURE  ·  CONCEPTUAL DIAGRAM")
    c.title(m, 110, "AI-Enabled Smart Agriculture platform", max_width=1456, size=50,
            max_lines=1)
    c.paragraph(m, 184,
                "Edge-first IoT: the ESP32 keeps controlling irrigation when the network is lost.",
                max_width=1450, size=18, color=MUTED, max_lines=1)

    chain = [
        ("Sensors", "soil · DHT22 · LDR", CYAN),
        ("ESP32", "local rules · pump safety", EMERALD),
        ("MQTT broker", "Mosquitto / Aedes dev", CYAN),
        ("FastAPI", "validate · persist · API", EMERALD),
        ("PostgreSQL", "readings · events · alerts", CYAN),
        ("Node-RED + Grafana", "control · analytics", EMERALD),
    ]
    box_w, gap, y, h = 222, 24, 360, 120
    xs = [m + index * (box_w + gap) for index in range(len(chain))]
    for index, (title, subtitle, accent) in enumerate(chain):
        c.node((xs[index], y, xs[index] + box_w, y + h), title, subtitle, accent=accent)
        if index < len(chain) - 1:
            c.arrow((xs[index] + box_w + 3, y + h // 2), (xs[index + 1] - 5, y + h // 2))

    # lane brackets
    hw_end = xs[1] + box_w
    c.draw.line([(xs[0], 330), (hw_end, 330)], fill=EMERALD, width=2)
    c.draw.line([(xs[0], 330), (xs[0], 340)], fill=EMERALD, width=2)
    c.draw.line([(hw_end, 330), (hw_end, 340)], fill=EMERALD, width=2)
    label = "VIRTUAL HARDWARE  ·  WOKWI SIMULATION"
    lw = text_width(c.draw, label, font("bold", 13))
    c.draw.text(((xs[0] + hw_end - lw) / 2, 304), label, font=font("bold", 13), fill=EMERALD)

    sw_start = xs[2]
    sw_end = xs[-1] + box_w
    c.draw.line([(sw_start, 330), (sw_end, 330)], fill=CYAN, width=2)
    c.draw.line([(sw_start, 330), (sw_start, 340)], fill=CYAN, width=2)
    c.draw.line([(sw_end, 330), (sw_end, 340)], fill=CYAN, width=2)
    label2 = "SOFTWARE  ·  REAL COMPONENTS"
    lw2 = text_width(c.draw, label2, font("bold", 13))
    c.draw.text(((sw_start + sw_end - lw2) / 2, 304), label2, font=font("bold", 13), fill=CYAN)

    # feedback loop
    y_fb = y + h + 42
    start = (xs[-1] + box_w // 2, y + h)
    end = (xs[2] + box_w // 2, y + h)
    c.draw.line([start, (start[0], y_fb), (end[0], y_fb)], fill=(120, 150, 170), width=2)
    c.arrow((end[0], y_fb), (end[0], y + h + 5), color=(120, 150, 170))
    c.draw.text((xs[3] + 10, y_fb + 8), "validated control commands",
                font=font("regular", 13), fill=MUTED)

    cards = [
        ("Edge safety", [
            "Hysteresis: 30/65 % soil, 32/28 °C, 300/500 lux",
            "Max pump runtime, cooldown, latched e-stop",
            "Invalid soil reading forces the pump off",
        ], EMERALD),
        ("MQTT contract", [
            "QoS 1, last will, command dedupe, acks",
            "Telemetry / status / control / actuators / alerts",
            "Reconnect with exponential backoff",
        ], CYAN),
        ("Data & analytics", [
            "7 PostgreSQL tables migrated with Alembic",
            "11 REST operations, Node-RED + Grafana",
            "Baseline prediction; water use is ESTIMATED",
        ], EMERALD),
    ]
    card_w = (1456 - 2 * 24) // 3
    for index, (title, items, accent) in enumerate(cards):
        x = m + index * (card_w + 24)
        c.card((x, 590, x + card_w, 748), title, accent=accent)
        c.bullets(x + 22, 638, items, max_width=card_w - 44, size=14, gap=8,
                  marker_color=accent)
    c.footer(m)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
LINKEDIN = [
    ("01-project-cover.png", linkedin_01_cover),
    ("02-problem-and-solution.png", linkedin_02_problem_solution),
    ("03-system-architecture.png", linkedin_03_architecture),
    ("04-iot-hardware-simulation.png", linkedin_04_hardware),
    ("05-mqtt-backend-and-dashboard.png", linkedin_05_mqtt_backend_dashboard),
    ("06-smart-irrigation-and-analytics.png", linkedin_06_irrigation_analytics),
    ("07-project-results-and-future-scope.png", linkedin_07_results_future),
]

INSTAGRAM = [
    ("01-project-introduction.png", instagram_01_intro),
    ("02-smart-sensor-monitoring.png", instagram_02_sensors),
    ("03-iot-system-architecture.png", instagram_03_architecture),
    ("04-predictive-irrigation-automation.png", instagram_04_predictive),
    ("05-complete-project-showcase.png", instagram_05_showcase),
]


def main() -> None:
    manifest = {"design": {"theme": "navy / emerald / cyan", "footer": GITHUB_URL}, "linkedin": [], "instagram": []}
    for filename, builder in LINKEDIN:
        canvas = Canvas(1200, 627, f"LinkedIn/{filename}")
        builder(canvas)
        path = LINKEDIN_DIR / filename
        canvas.save(path)
        manifest["linkedin"].append({"file": str(path.relative_to(ROOT)).replace("\\", "/"), "width": 1200, "height": 627})
    for filename, builder in INSTAGRAM:
        canvas = Canvas(1080, 1350, f"Instagram/{filename}")
        builder(canvas)
        path = INSTAGRAM_DIR / filename
        canvas.save(path)
        manifest["instagram"].append({"file": str(path.relative_to(ROOT)).replace("\\", "/"), "width": 1080, "height": 1350})

    manifest["issues"] = ISSUES

    architecture = Canvas(1600, 900, "Architecture/system-architecture.png")
    architecture_diagram(architecture)
    architecture_path = ROOT / "screenshots/Architecture/system-architecture.png"
    architecture.save(architecture_path)
    manifest["architecture"] = {
        "file": str(architecture_path.relative_to(ROOT)).replace("\\", "/"),
        "width": 1600,
        "height": 900,
        "note": "conceptual architecture diagram - not an application screenshot",
    }

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    print()
    if ISSUES:
        print(f"LAYOUT WARNINGS ({len(ISSUES)}):")
        for issue in ISSUES:
            print(f"  - {issue}")
    else:
        print("No layout overflow detected.")
    print(f"Manifest: {MANIFEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
