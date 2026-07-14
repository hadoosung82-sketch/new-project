import base64
import json
import logging
import urllib.error
import urllib.request

from .config import GEMINI_API_KEY, GEMINI_IMAGE_MODEL

logger = logging.getLogger(__name__)


def _thumbnail_prompt(title: str) -> str:
    return (
        "Create a 16:9 Korean news card-news thumbnail — editorial infographic style, not a photo.\n"
        f'Large bold Korean headline (must be perfectly legible): "{title}"\n'
        "Minimal design, off-white background, deep charcoal text, single warm accent color.\n"
        "No people, no stock-photo aesthetic, no watermark, no fake logos.\n"
        "Korean text must render sharp and legible."
    )


def generate_thumbnail(title: str) -> bytes | None:
    """Gemini(Nano Banana Pro)로 카드뉴스 표지 썸네일을 생성한다.

    GEMINI_API_KEY가 없거나 호출이 실패하면 None을 반환해 기존 흐름을 막지 않는다.
    """
    if not GEMINI_API_KEY:
        return None

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_IMAGE_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    body = {"contents": [{"parts": [{"text": _thumbnail_prompt(title)}]}]}
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read())
    except (urllib.error.URLError, TimeoutError) as exc:
        logger.warning("Gemini 썸네일 생성 실패: %s", exc)
        return None

    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    image_part = next((part for part in parts if "inlineData" in part), None)
    if not image_part:
        logger.warning("Gemini 응답에 이미지가 없습니다: %s", str(data)[:500])
        return None

    return base64.b64decode(image_part["inlineData"]["data"])
