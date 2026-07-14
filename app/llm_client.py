import json
import urllib.error
import urllib.request

from .config import ANTHROPIC_API_KEY, GEMINI_API_KEY, LLM_PROVIDER, OPENAI_API_KEY

GEMINI_TEXT_MODEL = "gemini-flash-latest"


def _resolve_provider() -> str:
    if LLM_PROVIDER != "auto":
        return LLM_PROVIDER
    if ANTHROPIC_API_KEY:
        return "anthropic"
    if OPENAI_API_KEY:
        return "openai"
    if GEMINI_API_KEY:
        return "gemini"
    raise RuntimeError(
        "ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY 중 하나는 설정되어야 합니다."
    )


def complete_json(system_prompt: str, user_prompt: str) -> dict:
    provider = _resolve_provider()
    if provider == "anthropic":
        text = _complete_anthropic(system_prompt, user_prompt)
    elif provider == "openai":
        text = _complete_openai(system_prompt, user_prompt)
    elif provider == "gemini":
        text = _complete_gemini(system_prompt, user_prompt)
    else:
        raise RuntimeError(f"알 수 없는 LLM_PROVIDER: {provider}")
    return _parse_json(text)


def _complete_anthropic(system_prompt: str, user_prompt: str) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    message = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=2000,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return "".join(block.text for block in message.content if block.type == "text")


def _complete_openai(system_prompt: str, user_prompt: str) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=OPENAI_API_KEY)
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def _complete_gemini(system_prompt: str, user_prompt: str) -> str:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_TEXT_MODEL}:generateContent?key={GEMINI_API_KEY}"
    )
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"parts": [{"text": user_prompt}]}],
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request) as response:
            data = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"Gemini API {exc.code}: {exc.read().decode('utf-8')[:500]}") from exc

    parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    return "".join(part.get("text", "") for part in parts)


def _parse_json(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"LLM 응답에서 JSON을 찾을 수 없습니다: {text!r}")
    return json.loads(text[start : end + 1])
