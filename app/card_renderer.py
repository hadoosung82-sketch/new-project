import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .config import CARD_FONT_PATH

FEED_CANVAS_SIZE = (1080, 1350)
SHORTS_CANVAS_SIZE = (1080, 1920)
BG_COLOR = (24, 24, 27)
ACCENT_COLOR = (250, 204, 21)
TEXT_COLOR = (250, 250, 250)
MUTED_COLOR = (161, 161, 170)
MARGIN = 90

_FALLBACK_FONT_PATHS = [
    "/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
]


def _resolve_font_path() -> str:
    candidates = [CARD_FONT_PATH] + _FALLBACK_FONT_PATHS
    for path in candidates:
        if path and Path(path).exists():
            return path
    raise FileNotFoundError(
        "한글을 지원하는 폰트를 찾을 수 없습니다. "
        "CARD_FONT_PATH 환경 변수에 .ttf 경로를 지정하거나 "
        "assets/fonts 에 폰트 파일(예: Noto Sans KR)을 넣어주세요."
    )


def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(_resolve_font_path(), size)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for ch in paragraph:
            test_line = line + ch
            if line and draw.textlength(test_line, font=font) > max_width:
                lines.append(line)
                line = ch
            else:
                line = test_line
        lines.append(line)
    return lines


def _draw_slide(
    index: int, total: int, heading: str, body: str, is_cover: bool, canvas_size: tuple[int, int]
) -> Image.Image:
    img = Image.new("RGB", canvas_size, BG_COLOR)
    draw = ImageDraw.Draw(img)
    max_text_width = canvas_size[0] - MARGIN * 2

    heading_font = _font(72 if is_cover else 58)
    body_font = _font(38)
    footer_font = _font(28)

    draw.rectangle([0, 0, 16, canvas_size[1]], fill=ACCENT_COLOR)

    heading_lines = _wrap(draw, heading, heading_font, max_text_width)
    line_height = 90 if is_cover else 74
    if is_cover:
        y = canvas_size[1] // 2 - (len(heading_lines) * line_height) // 2
    else:
        y = MARGIN + 40
    for line in heading_lines:
        draw.text((MARGIN, y), line, font=heading_font, fill=TEXT_COLOR)
        y += line_height

    if body:
        y += 30
        for line in _wrap(draw, body, body_font, max_text_width):
            draw.text((MARGIN, y), line, font=body_font, fill=MUTED_COLOR)
            y += 54

    footer = f"{index}/{total}"
    footer_width = draw.textlength(footer, font=footer_font)
    draw.text(
        (canvas_size[0] - MARGIN - footer_width, canvas_size[1] - MARGIN),
        footer,
        font=footer_font,
        fill=MUTED_COLOR,
    )
    return img


def render_slides(
    card_data: dict,
    output_dir: str,
    canvas_size: tuple[int, int] = FEED_CANVAS_SIZE,
    filename_prefix: str = "slide",
) -> list[str]:
    os.makedirs(output_dir, exist_ok=True)
    slides = card_data["slides"]
    total = len(slides)
    paths = []
    for i, slide in enumerate(slides, start=1):
        img = _draw_slide(
            index=i,
            total=total,
            heading=slide.get("heading", ""),
            body=slide.get("body", ""),
            is_cover=(i == 1),
            canvas_size=canvas_size,
        )
        path = os.path.join(output_dir, f"{filename_prefix}_{i:02d}.png")
        img.save(path)
        paths.append(path)
    return paths
