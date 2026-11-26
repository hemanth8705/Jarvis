"""
Download YouTube audio (default) or video from a list of URLs.

Install:
    pip install yt-dlp
    (ffmpeg on PATH is recommended: audio becomes .mp3, video streams get merged to .mp4.
     Without ffmpeg, audio is saved in its original format, e.g. .m4a, and video as a single file.)

Run (PowerShell or any shell):
    python download_youtube_audio.py                      # downloads AUDIO for every link in YOUTUBE_URLS below
    python download_youtube_audio.py URL1 URL2            # downloads AUDIO for the links given on the command line
    python download_youtube_audio.py --video URL1 URL2    # downloads VIDEO for the links given
    python download_youtube_audio.py --audio --video      # both audio and video (links from YOUTUBE_URLS)

Flags:
    --audio     download audio (default when neither flag is given)
    --video     download video
    --out DIR   output root folder (default: outputs, next to this file)

Output:
    outputs/audio/<title>.mp3
    outputs/video/<title>.mp4

If no links are passed on the command line, the YOUTUBE_URLS list below is used.
"""

import argparse
import shutil
import sys
from pathlib import Path

from yt_dlp import YoutubeDL


# Add all your YouTube URLs here. Used only when no links are given on the command line.
YOUTUBE_URLS = [
    "https://youtu.be/JityPQN5uT4",
    "https://youtu.be/kjSnXveW-SI",
    "https://youtu.be/nL9K6jRDxZ8",
    "https://youtu.be/pA8vgLn7rXo",
    "https://youtu.be/Jy-yyqXY7-4",
    "https://youtu.be/GbjJkZLRQa0",
    "https://youtu.be/7znUyKtoTEY",
]

# Be gentle with YouTube: random pause between videos, retry on transient errors.
RATE_LIMIT_OPTS = {
    "sleep_interval": 3,
    "max_sleep_interval": 8,
    "retries": 5,
    "fragment_retries": 5,
}

DEFAULT_OUT = Path(__file__).resolve().parent / "outputs"
HAS_FFMPEG = shutil.which("ffmpeg") is not None


def download_audio(urls, out_dir: Path):
    """Save the audio track of each URL into out_dir/audio."""
    opts = {
        "format": "bestaudio/best",
        "outtmpl": str(out_dir / "audio" / "%(title)s.%(ext)s"),
        "noplaylist": True,
        "ignoreerrors": True,
        **RATE_LIMIT_OPTS,
    }
    if HAS_FFMPEG:
        opts["postprocessors"] = [
            {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
        ]
    else:
        print("ffmpeg not found: saving audio in its original format (no mp3 conversion).")
    with YoutubeDL(opts) as ydl:
        ydl.download(urls)


def download_video(urls, out_dir: Path):
    """Save the video of each URL into out_dir/video."""
    opts = {
        "format": "bestvideo+bestaudio/best" if HAS_FFMPEG else "best",
        "outtmpl": str(out_dir / "video" / "%(title)s.%(ext)s"),
        "noplaylist": True,
        "ignoreerrors": True,
        **RATE_LIMIT_OPTS,
    }
    if HAS_FFMPEG:
        opts["merge_output_format"] = "mp4"
    else:
        print("ffmpeg not found: downloading the best single-file video (may be lower quality).")
    with YoutubeDL(opts) as ydl:
        ydl.download(urls)


def main():
    parser = argparse.ArgumentParser(description="Download YouTube audio/video from a list of links.")
    parser.add_argument("urls", nargs="*", help="YouTube links (falls back to YOUTUBE_URLS in this file)")
    parser.add_argument("--audio", action="store_true", help="download audio (default)")
    parser.add_argument("--video", action="store_true", help="download video")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="output root folder")
    args = parser.parse_args()

    urls = [u.strip() for u in (args.urls or YOUTUBE_URLS) if u.strip()]
    if not urls:
        print("No links given. Pass them on the command line or fill YOUTUBE_URLS in this file.")
        return 1

    want_audio = args.audio or not args.video  # audio is the default
    want_video = args.video
    out_dir = Path(args.out)

    if want_audio:
        print(f"Downloading audio for {len(urls)} link(s)...")
        download_audio(urls, out_dir)
    if want_video:
        print(f"Downloading video for {len(urls)} link(s)...")
        download_video(urls, out_dir)

    print(f"\nDone. Files saved under: {out_dir.resolve()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
