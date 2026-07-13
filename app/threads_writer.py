from .llm_client import complete_json

THREADS_MAX_TOKENS = 800

SYSTEM_PROMPT = (
    "당신은 쓰레드(Threads)에서 블로그 트래픽을 끌어오는 데 능한 SNS 마케터입니다. "
    "짧고 스크롤을 멈추게 하는 글로 블로그 링크 클릭을 유도합니다."
)

USER_PROMPT_TEMPLATE = """블로그 글 정보:
제목: {title}
요약: {summary}
핵심 사실:
{facts_block}

위 내용을 바탕으로 쓰레드(Threads)에 올릴 게시글을 작성하세요.

요구사항:
- 첫 줄은 강한 후킹 문장(질문형이나 숫자 제시)
- 본문은 3~5줄, 이모지 최소한으로 핵심만 요약
- 마지막 줄은 "자세한 내용은 댓글/프로필 링크 확인" 같은 CTA로 블로그 유입 유도
- 전체 400자 이내
- 해시태그 3~5개를 마지막에 별도 줄로 추가

JSON으로만 응답하세요:
{{
  "body": "쓰레드 게시글 전체 텍스트",
  "hashtags": ["#태그1", "#태그2", "..."]
}}
"""


def generate_threads_post(keyword_item: dict, blog_google: dict) -> dict:
    facts = "\n".join(f"- {f}" for f in keyword_item.get("supporting_facts", [])) or "- (제공된 사실 없음)"
    prompt = USER_PROMPT_TEMPLATE.format(
        title=blog_google.get("title", keyword_item["keyword"]),
        summary=blog_google.get("meta_description", ""),
        facts_block=facts,
    )
    data = complete_json(SYSTEM_PROMPT, prompt, max_tokens=THREADS_MAX_TOKENS)
    if not data.get("body"):
        raise ValueError(f"예상치 못한 쓰레드 게시글 구조입니다: {data!r}")
    return data
