import trafilatura


class ArticleExtractionError(Exception):
    pass


def fetch_article(url: str) -> dict:
    downloaded = trafilatura.fetch_url(url)
    if not downloaded:
        raise ArticleExtractionError(f"페이지를 가져올 수 없습니다: {url}")

    text = trafilatura.extract(downloaded, include_comments=False, include_tables=False)
    metadata = trafilatura.extract_metadata(downloaded)
    title = (metadata.title if metadata else None) or url

    if not text:
        raise ArticleExtractionError(f"기사 본문을 추출할 수 없습니다: {url}")

    return {"title": title, "text": text}
