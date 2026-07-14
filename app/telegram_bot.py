import logging
import re
import tempfile
from pathlib import Path

from telegram import InputMediaPhoto, Update
from telegram.ext import Application, ContextTypes, MessageHandler, filters

from .article_extractor import ArticleExtractionError, fetch_article
from .card_renderer import render_slides
from .config import TELEGRAM_BOT_TOKEN
from .image_generator import generate_thumbnail
from .summarizer import generate_card_news
from .video_renderer import render_video

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

URL_PATTERN = re.compile(r"https?://\S+")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    text = update.message.text or ""
    match = URL_PATTERN.search(text)
    if not match:
        await update.message.reply_text("뉴스 기사 링크를 보내주세요.")
        return

    url = match.group(0)
    status = await update.message.reply_text("기사를 분석하고 카드뉴스를 만들고 있어요...")

    try:
        article = fetch_article(url)
        card_data = generate_card_news(article["title"], article["text"])

        with tempfile.TemporaryDirectory() as tmp_dir:
            slide_paths = render_slides(card_data, tmp_dir)
            video_path = render_video(slide_paths, str(Path(tmp_dir) / "cardnews.mp4"))

            thumbnail = generate_thumbnail(card_data["title"])
            if thumbnail:
                await update.message.reply_photo(thumbnail, caption=f"{card_data['title']} (AI 썸네일)")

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


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN 환경 변수가 설정되지 않았습니다.")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    logger.info("텔레그램 봇 시작")
    app.run_polling()


if __name__ == "__main__":
    main()
