from .llm_client import complete_json

SYSTEM_PROMPT = (
    "당신은 네이버/구글 SEO와 애드센스·애드포스트 수익화에 정통한 콘텐츠 기획자입니다. "
    "블로거가 붙여넣은 '이번 주 키워드 리포트' 원문을 읽고, 그 안에 등장하는 키워드 주제들을 "
    "식별한 뒤 수익성(광고 단가, 상업적 검색 의도)과 관심도(검색량, 클릭 가능성), 경쟁도를 "
    "평가해 우선순위를 매기는 사람입니다. 근거 없는 수치를 새로 지어내지 말고, "
    "원문에 있는 사실(가격, 통계, 수치, 설명)만 supporting_facts로 뽑아내세요."
)

USER_PROMPT_TEMPLATE = """다음은 블로거가 정리한 이번 주 키워드 리포트 원문입니다.

---
{raw_text}
---

이 원문 안에서 다룰 수 있는 키워드 주제들을 찾아 분석해주세요. 아래 JSON 형식으로만 응답하세요 (다른 설명 없이 JSON만):

{{
  "keywords": [
    {{
      "keyword": "대표 키워드 (예: 마운자로 가격 부작용)",
      "profitability_score": 1-10 사이 정수 (광고 단가, 구매/상업 의도 기준),
      "interest_score": 1-10 사이 정수 (검색량, 시의성, 클릭 가능성 기준),
      "competition_note": "경쟁도나 발행 타이밍에 대한 한 줄 설명",
      "search_intent": "즉답형 | 설명형 | 비교형 | 문제해결형 중 하나와 이유",
      "reason": "이 키워드를 이렇게 평가한 이유 (1~2문장)",
      "supporting_facts": ["원문에서 뽑아낸 구체적 사실/수치 1", "사실 2", "..."],
      "longtail_keywords": ["롱테일 키워드1", "롱테일 키워드2", "..."]
    }}
  ],
  "recommended_keyword": "keywords 중 수익성과 관심도를 종합했을 때 가장 먼저 발행해야 할 대표 키워드",
  "recommendation_reason": "왜 이 키워드를 1순위로 뽑았는지 2~3문장"
}}
"""


def analyze_keywords(raw_text: str) -> dict:
    prompt = USER_PROMPT_TEMPLATE.format(raw_text=raw_text[:8000])
    data = complete_json(SYSTEM_PROMPT, prompt)
    if not data.get("keywords") or not data.get("recommended_keyword"):
        raise ValueError(f"예상치 못한 키워드 분석 구조입니다: {data!r}")
    return data


def pick_recommended(analysis: dict) -> dict:
    recommended_name = analysis["recommended_keyword"]
    for item in analysis["keywords"]:
        if item["keyword"] == recommended_name:
            return item
    return analysis["keywords"][0]
