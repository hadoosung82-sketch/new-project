from .llm_client import complete_json

SYSTEM_PROMPT = (
    "당신은 뉴스 기사를 소셜 미디어 카드뉴스용으로 각색하는 편집자입니다. "
    "주어진 기사 본문을 읽고, 핵심 내용을 담은 카드뉴스를 JSON으로 만드세요."
)

USER_PROMPT_TEMPLATE = """다음은 뉴스 기사입니다.

제목: {title}
본문:
{body}

이 기사를 바탕으로 카드뉴스를 만들어주세요. 아래 JSON 형식으로만 응답하세요 (다른 설명 없이 JSON만):

{{
  "title": "카드뉴스 전체 제목 (20자 이내)",
  "slides": [
    {{"heading": "슬라이드 소제목 (15자 이내)", "body": "슬라이드 본문 (60자 이내, 한 문장)"}}
  ]
}}

슬라이드는 표지 1장, 핵심 내용 3~6장, 마무리 1장으로 총 {num_slides}장 내외로 구성하세요.
표지 슬라이드는 body를 비워두고 heading에 제목만 넣으세요.
"""


def generate_card_news(title: str, body: str, num_slides: int = 6) -> dict:
    prompt = USER_PROMPT_TEMPLATE.format(title=title, body=body[:6000], num_slides=num_slides)
    data = complete_json(SYSTEM_PROMPT, prompt)
    if "title" not in data or not data.get("slides"):
        raise ValueError(f"예상치 못한 카드뉴스 구조입니다: {data!r}")
    return data
