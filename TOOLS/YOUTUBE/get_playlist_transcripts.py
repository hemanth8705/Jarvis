"""
Download transcripts for every video in a YouTube playlist.

Install:
    pip install yt-dlp youtube-transcript-api

Run (PowerShell or any shell):
    python get_playlist_transcripts.py "https://www.youtube.com/playlist?list=PLTKMiZHVd_2Licpov-ZK24j6oUnbhiPkm"

Optional:
    --out transcripts     output folder (default: transcripts)
    --lang en             preferred caption language (default: en)

Output:
    transcripts/01_<title>.txt, 02_<title>.txt, ...   one file per video
    transcripts/ALL_TRANSCRIPTS.md                     everything in one file (attach this to Claude)
    transcripts/FAILED.txt                             only if some videos had no captions
"""

import argparse
import re
import sys
import tempfile
from pathlib import Path

from yt_dlp import YoutubeDL
from youtube_transcript_api import YouTubeTranscriptApi


def safe_name(text: str, limit: int = 80) -> str:
    text = re.sub(r'[\\/:*?"<>|]+', "", text).strip()
    text = re.sub(r"\s+", "_", text)
    return text[:limit] or "untitled"


def list_playlist(url: str):
    """Return (playlist_title, [(video_id, title), ...]) without downloading anything."""
    opts = {"quiet": True, "extract_flat": True, "skip_download": True}
    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    entries = [(e["id"], e.get("title") or e["id"]) for e in info.get("entries", []) if e]
    return info.get("title", "playlist"), entries


def chunk_paragraphs(lines, per_paragraph: int = 8):
    """Group short caption lines into readable paragraphs."""
    return "\n\n".join(
        " ".join(lines[i : i + per_paragraph]) for i in range(0, len(lines), per_paragraph)
    )


def via_transcript_api(video_id: str, lang: str):
    api = YouTubeTranscriptApi()
    fetched = api.fetch(video_id, languages=[lang, f"{lang}-US", f"{lang}-GB"])
    lines = [s.text.replace("\n", " ").strip() for s in fetched]
    return chunk_paragraphs([l for l in lines if l])


def clean_vtt(vtt_text: str):
    """Turn a .vtt caption file into a list of de-duplicated text lines."""
    lines, last = [], ""
    for raw in vtt_text.splitlines():
        line = raw.strip()
        if (
            not line
            or line.startswith(("WEBVTT", "Kind:", "Language:", "NOTE"))
            or "-->" in line
            or line.isdigit()
        ):
            continue
        line = re.sub(r"<[^>]+>", "", line).strip()  # strip <c> and timestamp tags
        if line and line != last:  # auto-captions repeat each line
            lines.append(line)
            last = line
    return lines


def via_ytdlp(video_id: str, lang: str):
    """Fallback: let yt-dlp fetch the (auto-)captions as VTT."""
    with tempfile.TemporaryDirectory() as tmp:
        opts = {
            "quiet": True,
            "skip_download": True,
            "writesubtitles": True,
            "writeautomaticsub": True,
            "subtitleslangs": [f"{lang}.*", lang],
            "subtitlesformat": "vtt",
            "outtmpl": str(Path(tmp) / "%(id)s.%(ext)s"),
        }
        with YoutubeDL(opts) as ydl:
            ydl.download([f"https://www.youtube.com/watch?v={video_id}"])
        files = list(Path(tmp).glob("*.vtt"))
        if not files:
            raise RuntimeError("no captions found")
        return chunk_paragraphs(clean_vtt(files[0].read_text(encoding="utf-8", errors="ignore")))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("playlist_url")
    parser.add_argument("--out", default="transcripts")
    parser.add_argument("--lang", default="en")
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    print("Reading playlist...")
    playlist_title, videos = list_playlist(args.playlist_url)
    print(f"Playlist: {playlist_title} ({len(videos)} videos)\n")

    combined = [f"# {playlist_title}\n\nSource: {args.playlist_url}\n"]
    failed = []

    for i, (vid, title) in enumerate(videos, 1):
        print(f"[{i}/{len(videos)}] {title}")
        text = None
        try:
            text = via_transcript_api(vid, args.lang)
        except Exception as e1:
            print(f"    transcript-api failed ({type(e1).__name__}), trying yt-dlp...")
            try:
                text = via_ytdlp(vid, args.lang)
            except Exception as e2:
                print(f"    FAILED: {e2}")
                failed.append(f"{i:02d} | {title} | https://www.youtube.com/watch?v={vid}")
                continue

        header = f"{title}\nhttps://www.youtube.com/watch?v={vid}\n\n"
        (out / f"{i:02d}_{safe_name(title)}.txt").write_text(header + text, encoding="utf-8")
        combined.append(f"\n\n---\n\n## {i:02d}. {title}\n\nhttps://www.youtube.com/watch?v={vid}\n\n{text}\n")

    (out / "ALL_TRANSCRIPTS.md").write_text("".join(combined), encoding="utf-8")
    if failed:
        (out / "FAILED.txt").write_text("\n".join(failed), encoding="utf-8")

    print(f"\nDone. {len(videos) - len(failed)}/{len(videos)} transcripts saved in: {out.resolve()}")
    print(f"Attach this file to Claude: {(out / 'ALL_TRANSCRIPTS.md').resolve()}")
    if failed:
        print(f"{len(failed)} videos had no captions; see FAILED.txt")


if __name__ == "__main__":
    sys.exit(main())