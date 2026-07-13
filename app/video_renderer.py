from moviepy import ImageClip, concatenate_videoclips

SLIDE_DURATION = 3.0
FPS = 30


def render_video(image_paths: list[str], output_path: str, slide_duration: float = SLIDE_DURATION) -> str:
    clips = [ImageClip(path, duration=slide_duration) for path in image_paths]
    video = concatenate_videoclips(clips, method="compose")
    video.write_videofile(output_path, fps=FPS, codec="libx264", audio=False, logger=None)
    return output_path
