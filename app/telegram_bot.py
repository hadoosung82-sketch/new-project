import io
import logging
import re
import tempfile
from pathlib import Path

from telegram import InputMediaPhoto, Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from .article_extractor import ArticleExtractionError, fetch_article
from .blog_writer import generate_blog_set
from .card_renderer import FEED_CANVAS_SIZE, SHORTS_CANVAS_SIZE, render_slides
from .config import TELEGRAM_BOT_TOKEN
from .keyword_analyzer import analyze_keywords, pick_recommended
from .summarizer import generate_card_news
from .threads_writer import generate_threads_post
from .video_renderer import render_video

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

URL_PATTERN = re.compile(r"https?://\S+")

PLATFORM_LABELS = {
    "google": "구글 블로거(Blogger) - 애드센스 최적화",
    "tistory": "티스토리(Tistory) - 애드센스 최적화",
    "naver": "네이버 블로그 - 애드포스트 최적화",
}

START_MESSAGE = (
    "안녕하세요! 두 가지 방식으로 사용할 수 있어요.\n\n"
    "1) 뉴스 기사 URL을 보내면 → 카드뉴스 이미지 + 영상을 만들어드려요.\n"
    "2) 키워드 리포트(주제, 관련 사실/수치 등)를 텍스트로 보내면 → "
    "수익성/관심도를 분석해 가장 유망한 키워드를 고른 뒤 아래를 순서대로 만들어드려요.\n"
    "  • 구글 블로거용 / 티스토리용 (애드센스 최적화) / 네이버 블로그용 (애드포스트 최적화) 글 3종\n"
    "  • 블로그 유입용 쓰레드(Threads) 요약 게시글\n"
    "  • 인스타그램 피드용 카드뉴스 이미지 (4:5)\n"
    "  • 인스타그램 릴스 / 틱톡 / 유튜브 쇼츠 업로드용 세로 영상 (9:16)"
)


async def handle_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(START_MESSAGE)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text or ""
    match = URL_PATTERN.search(text)
    if match:
        await handle_url_message(update, match.group(0))
    else:
        await handle_keyword_message(update, text)


async def handle_url_message(update: Update, url: str) -> None:
    status = await update.message.reply_text("기사를 분석하고 카드뉴스를 만들고 있어요...")

    try:
        article = fetch_article(url)
        card_data = generate_card_news(article["title"], article["text"])

        with tempfile.TemporaryDirectory() as tmp_dir:
            slide_paths = render_slides(card_data, tmp_dir)
            video_path = render_video(slide_paths, str(Path(tmp_dir) / "cardnews.mp4"))

            media = [InputMediaPhoto(open(path, "rb")) for path in slide_paths]
            await update.message.reply_media_group(media)
            with open(video_path, "rb") as video_file:
                await update.message.reply_video(video_file, caption=card_data["title"])
    except ArticleExtractionError as exc:
        await update.message.reply_text(f"기사를 가져오지 못했어요: {exc}")
    except Exception:
        logger.exception("카드뉴스 생성 실패: %s", url)
        await update.message.reply_text("카드뉴스를 만드는 중 오류가 발생했어요. 잠시 후 다시 시도해주세요.")
    finally:
        await status.delete()


def _format_ranking(analysis: dict) -> str:
    lines = ["📊 키워드 분석 결과\n"]
    for item in analysis["keywords"]:
        lines.append(
            f"• {item['keyword']} — 수익성 {item['profitability_score']}/10, "
            f"관심도 {item['interest_score']}/10\n  {item['reason']}"
        )
    lines.append(f"\n✅ 1순위 추천: {analysis['recommended_keyword']}")
    lines.append(analysis["recommendation_reason"])
    return "\n".join(lines)


def _format_blog_document(platform: str, data: dict) -> str:
    label = PLATFORM_LABELS.get(platform, platform)
    tags = " ".join(data.get("tags", []))
    return (
        f"[{label}]\n\n"
        f"제목: {data['title']}\n\n"
        f"메타 설명/요약: {data.get('meta_description', '')}\n\n"
        f"태그: {tags}\n\n"
        f"{'-' * 40}\n\n"
        f"{data['body']}"
    )


async def handle_keyword_message(update: Update, raw_text: str) -> None:
    status = await update.message.reply_text("키워드를 분석하고 있어요...")

    try:
        analysis = analyze_keywords(raw_text)
        recommended = pick_recommended(analysis)
        await update.message.reply_text(_format_ranking(analysis))

        await status.edit_text(f"'{recommended['keyword']}' 블로그 글 3종을 작성하고 있어요...")
        blog_set = generate_blog_set(recommended, raw_text)

        for platform in ("google", "tistory", "naver"):
            content = _format_blog_document(platform, blog_set[platform])
            file_bytes = io.BytesIO(content.encode("utf-8"))
            await update.message.reply_document(
                document=file_bytes,
                filename=f"blog_{platform}.txt",
                caption=PLATFORM_LABELS[platform],
            )

        await status.edit_text(f"'{recommended['keyword']}' 쓰레드 요약을 만들고 있어요...")
        threads_post = generate_threads_post(recommended, blog_set["google"])
        threads_text = threads_post["body"]
        hashtags = " ".join(threads_post.get("hashtags", []))
        await update.message.reply_text(f"🧵 쓰레드 게시글\n\n{threads_text}\n\n{hashtags}")

        await status.edit_text(f"'{recommended['keyword']}' 카드뉴스와 쇼츠 영상을 만들고 있어요...")
        card_data = generate_card_news(blog_set["google"]["title"], blog_set["naver"]["body"])

        with tempfile.TemporaryDirectory() as tmp_dir:
            feed_paths = render_slides(card_data, tmp_dir, canvas_size=FEED_CANVAS_SIZE, filename_prefix="feed")
            shorts_paths = render_slides(
                card_data, tmp_dir, canvas_size=SHORTS_CANVAS_SIZE, filename_prefix="shorts"
            )
            shorts_video_path = render_video(shorts_paths, str(Path(tmp_dir) / "shorts.mp4"))

            feed_media = [InputMediaPhoto(open(path, "rb")) for path in feed_paths]
            await update.message.reply_media_group(feed_media)
            await update.message.reply_text("📸 인스타그램 피드용 카드뉴스 (4:5) — 위 이미지를 그대로 캐러셀로 업로드하세요.")

            with open(shorts_video_path, "rb") as video_file:
                await update.message.reply_video(
                    video_file,
                    caption="🎬 인스타그램 릴스 / 틱톡 / 유튜브 쇼츠 업로드용 세로 영상 (9:16)",
                )

        await status.edit_text(f"'{recommended['keyword']}' 콘텐츠 생성 완료!")
    except Exception:
        logger.exception("키워드 콘텐츠 생성 실패")
        await update.message.reply_text("콘텐츠를 만드는 중 오류가 발생했어요. 잠시 후 다시 시도해주세요.")
        await status.delete()


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN 환경 변수가 설정되지 않았습니다.")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", handle_start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("텔레그램 봇 시작")
    app.run_polling()


if __name__ == "__main__":
    main()
