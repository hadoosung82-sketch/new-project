from .llm_client import complete_json

BLOG_MAX_TOKENS = 8192

COMMON_RULES = (
    "아래 '확보된 사실'에 없는 가격/수치/통계는 절대로 새로 지어내지 마세요. "
    "확보된 사실이 부족하면 일반적인 설명으로 채우고 구체적인 숫자를 만들어내지 마세요. "
    "의료/건강/가격 정보에는 '정보 제공 목적이며 실제 조건은 변동될 수 있다'는 취지의 안내를 자연스럽게 포함하세요."
)


def _facts_block(keyword_item: dict) -> str:
    facts = "\n".join(f"- {f}" for f in keyword_item.get("supporting_facts", [])) or "- (제공된 사실 없음)"
    longtails = ", ".join(keyword_item.get("longtail_keywords", []))
    return (
        f"대표 키워드: {keyword_item['keyword']}\n"
        f"검색 의도: {keyword_item.get('search_intent', '')}\n"
        f"롱테일 키워드: {longtails}\n"
        f"확보된 사실:\n{facts}"
    )


GOOGLE_SYSTEM_PROMPT = (
    "당신은 구글 애드센스 수익화에 특화된 SEO 블로그 작가입니다. "
    "Google Blogger에 그대로 붙여넣을 수 있는, 애드센스 승인 정책(독창성, 실질적 정보량)을 만족하는 "
    "고품질 SEO 글을 씁니다."
)

GOOGLE_USER_TEMPLATE = """{facts_block}

원본 참고 맥락:
{raw_context}

위 정보로 Google Blogger용 블로그 글을 작성하세요. {common_rules}

요구사항:
- 서론에서 핵심 답을 먼저 제시하는 구조(피처드 스니펫 대응), 이후 소제목(##, ###)으로 구조화
- 목차, 핵심 요약표(마크다운 표), FAQ 섹션(3~5개 Q&A) 포함
- 애드센스 광고를 넣기 좋은 위치 2~3곳을 본문 중간에 "[광고 삽입 위치]" 표시로 자연스럽게 남길 것
- 전체 1500~2500자 분량의 본문(body)
- 자연스러운 키워드 반복(과도한 반복 금지), 클릭베이트 금지

JSON으로만 응답하세요:
{{
  "platform": "google",
  "title": "SEO 제목 (60자 이내)",
  "meta_description": "메타 설명 (155자 이내)",
  "tags": ["태그1", "태그2", "..."],
  "body": "마크다운 본문 전체"
}}
"""

TISTORY_SYSTEM_PROMPT = (
    "당신은 티스토리에서 애드센스 수익을 내는 파워블로거입니다. "
    "티스토리 특유의 캐주얼하면서도 정보 밀도 높은 톤으로, 체류시간을 늘리는 글을 씁니다."
)

TISTORY_USER_TEMPLATE = """{facts_block}

원본 참고 맥락:
{raw_context}

위 정보로 티스토리(Tistory)용 블로그 글을 작성하세요. {common_rules}

요구사항:
- 후킹되는 도입부(공감형 질문이나 상황 제시) 후 목차 제공
- 리스트와 표를 적극 활용해 가독성을 높일 것
- 관련 글을 이어볼 수 있도록 "[관련 글 링크]" 표시를 2곳 정도 자연스럽게 배치
- 애드센스 광고 삽입 위치 2~3곳을 "[광고 삽입 위치]"로 표시
- 전체 1500~2500자 분량의 본문(body)
- 말미에 카테고리 추천과 태그 제안

JSON으로만 응답하세요:
{{
  "platform": "tistory",
  "title": "제목 (60자 이내)",
  "meta_description": "메타 설명 (155자 이내)",
  "tags": ["태그1", "태그2", "..."],
  "body": "마크다운 본문 전체"
}}
"""

NAVER_SYSTEM_PROMPT = (
    "당신은 네이버 애드포스트 수익화에 특화된 네이버 블로그 인플루언서입니다. "
    "네이버 C-Rank/D.I.A. 로직에 맞는, 경험담 톤이 섞인 정보성 글을 씁니다. "
    "HTML 태그는 절대 쓰지 않고 순수 텍스트와 이모지 소제목만 사용합니다."
)

NAVER_USER_TEMPLATE = """{facts_block}

원본 참고 맥락:
{raw_context}

위 정보로 네이버 블로그(애드포스트 최적화)용 글을 작성하세요. {common_rules}

요구사항:
- 첫 200자 안에 대표 키워드를 자연스럽게 포함
- 이모지가 붙은 소제목(예: 📊, ✅, 🔍)으로 섹션 구분, 문단은 2~3문장 이내로 짧게
- 사진이 들어갈 자리에 "[사진: 설명]" 표시를 3곳 이상 배치
- 표가 필요하면 네이버 블로그에서 바로 쓸 수 있는 간단한 표 형태로 제공
- 애드포스트 정책(의료광고법, 과장광고 금지)을 고려해 단정적 의학적 주장은 피하고 "~로 알려져 있다", "~로 보고된다" 같은 완곡한 표현 사용
- 전체 1200~2000자 분량의 본문(body)
- 마지막에 해시태그 10개(#으로 시작)

JSON으로만 응답하세요:
{{
  "platform": "naver",
  "title": "제목 (네이버 검색에 잘 걸리는 자연스러운 제목)",
  "meta_description": "블로그 요약/서두에 쓸 한두 문장",
  "tags": ["#해시태그1", "#해시태그2", "..."],
  "body": "본문 전체 (HTML 태그 없이 순수 텍스트)"
}}
"""


def _generate_one(system_prompt: str, user_template: str, keyword_item: dict, raw_context: str) -> dict:
    prompt = user_template.format(
        facts_block=_facts_block(keyword_item),
        raw_context=raw_context[:4000],
        common_rules=COMMON_RULES,
    )
    data = complete_json(system_prompt, prompt, max_tokens=BLOG_MAX_TOKENS)
    if not data.get("title") or not data.get("body"):
        raise ValueError(f"예상치 못한 블로그 글 구조입니다: {data!r}")
    return data


def generate_blog_set(keyword_item: dict, raw_context: str) -> dict:
    return {
        "google": _generate_one(GOOGLE_SYSTEM_PROMPT, GOOGLE_USER_TEMPLATE, keyword_item, raw_context),
        "tistory": _generate_one(TISTORY_SYSTEM_PROMPT, TISTORY_USER_TEMPLATE, keyword_item, raw_context),
        "naver": _generate_one(NAVER_SYSTEM_PROMPT, NAVER_USER_TEMPLATE, keyword_item, raw_context),
    }
