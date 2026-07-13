import json

from .config import ANTHROPIC_API_KEY, LLM_PROVIDER, OPENAI_API_KEY


def _resolve_provider() -> str:
    if LLM_PROVIDER != "auto":
        return LLM_PROVIDER
    if ANTHROPIC_API_KEY:
        return "anthropic"
    if OPENAI_API_KEY:
        return "openai"
    raise RuntimeError("ANTHROPIC_API_KEY 또는 OPENAI_API_KEY 중 하나는 설정되어야 합니다.")


def complete_json(system_prompt: str, user_prompt: str, max_tokens: int = 2000) -> dict:
    provider = _resolve_provider()
    if provider == "anthropic":
        text = _complete_anthropic(system_prompt, user_prompt, max_tokens)
    elif provider == "openai":
        text = _complete_openai(system_prompt, user_prompt, max_tokens)
    else:
        raise RuntimeError(f"알 수 없는 LLM_PROVIDER: {provider}")
    return _parse_json(text)


def _complete_anthropic(system_prompt: str, user_prompt: str, max_tokens: int) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    message = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=max_tokens,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return "".join(block.text for block in message.content if block.type == "text")


def _complete_openai(system_prompt: str, user_prompt: str, max_tokens: int) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def _parse_json(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(
            "LLM 응답에서 JSON을 찾을 수 없습니다 (max_tokens 제한에 걸려 응답이 중간에 잘렸을 수 있습니다): "
            f"{text!r}"
        )
    # strict=False: LLM output sometimes contains raw newlines/control chars inside
    # string values instead of escaping them as \n, which json.loads rejects by default.
    return json.loads(text[start : end + 1], strict=False)
