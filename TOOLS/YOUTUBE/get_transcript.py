# Fetch YouTube video metadata and transcripts for multiple URLs, then print a full report for each video.

from urllib.parse import parse_qs, urlparse

import yt_dlp
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
)


# Add all your YouTube URLs here.
YOUTUBE_URLS = [
"https://www.youtube.com/watch?v=kspZP5BgkEU"
]


def extract_video_id(url):
    """Extract the YouTube video ID from common URL formats."""
    parsed = urlparse(url.strip())
    host = (parsed.hostname or "").lower()

    if host in ("youtube.com", "www.youtube.com", "m.youtube.com"):
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [None])[0]

        parts = parsed.path.strip("/").split("/")
        if len(parts) >= 2 and parts[0] in ("embed", "shorts", "v", "live"):
            return parts[1]

    elif host == "youtu.be":
        return parsed.path.strip("/").split("/")[0] or None

    return None


def get_video_metadata(url):
    """Retrieve available video metadata without downloading the video."""
    options = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "noplaylist": True,
    }

    with yt_dlp.YoutubeDL(options) as ydl:
        return ydl.extract_info(url, download=False)


def get_transcript(video_id):
    """Retrieve an English transcript, or fall back to another language."""
    api = YouTubeTranscriptApi()
    transcript_list = api.list(video_id)

    try:
        transcript = transcript_list.find_transcript(["en"])
    except NoTranscriptFound:
        available = list(transcript_list)

        if not available:
            return None, "No transcript tracks available."

        transcript = available[0]

    fetched = transcript.fetch()
    text = " ".join(segment.text for segment in fetched)

    return {
        "language": transcript.language,
        "language_code": transcript.language_code,
        "is_generated": transcript.is_generated,
        "text": text,
    }, None


def format_duration(seconds):
    """Convert duration in seconds to HH:MM:SS."""
    if seconds is None:
        return "Unknown"

    seconds = int(seconds)
    hours, remainder = divmod(seconds, 3600)
    minutes, secs = divmod(remainder, 60)

    return f"{hours:02}:{minutes:02}:{secs:02}"


def process_video(url):
    """Print all available metadata and transcript for one video."""
    print("\n" + "=" * 80)
    print("PROCESSING YOUTUBE VIDEO")
    print("=" * 80)
    print(f"Input URL: {url}")

    video_id = extract_video_id(url)

    if not video_id:
        print("Error: Invalid YouTube URL.")
        return

    print(f"Video ID: {video_id}")

    # Fetch video metadata.
    try:
        info = get_video_metadata(url)

        print("\n--- VIDEO INFORMATION ---")
        print(f"Title: {info.get('title') or 'Unknown'}")
        print(f"Video URL: {info.get('webpage_url') or url}")
        print(f"Channel: {info.get('channel') or info.get('uploader') or 'Unknown'}")
        print(f"Channel ID: {info.get('channel_id') or 'Unknown'}")
        print(f"Uploader: {info.get('uploader') or 'Unknown'}")
        print(f"Upload Date: {info.get('upload_date') or 'Unknown'}")
        print(f"Duration: {format_duration(info.get('duration'))}")
        print(f"Views: {info.get('view_count', 'Unknown')}")
        print(f"Likes: {info.get('like_count', 'Unknown')}")
        print(f"Description:\n{info.get('description') or 'Not available'}")

        tags = info.get("tags") or []
        print(f"Tags: {', '.join(tags) if tags else 'Not available'}")

        categories = info.get("categories") or []
        print(
            f"Categories: {', '.join(categories) if categories else 'Not available'}"
        )

    except Exception as e:
        print(f"\nMetadata retrieval failed: {e}")

    # Fetch transcript even if metadata retrieval failed.
    print("\n--- TRANSCRIPT ---")

    try:
        transcript, error = get_transcript(video_id)

        if error:
            print(f"Transcript status: {error}")
        else:
            print(f"Language: {transcript['language']}")
            print(f"Language code: {transcript['language_code']}")
            print(
                "Generated automatically: "
                f"{transcript['is_generated']}"
            )
            print("\nFull Transcript:\n")
            print(transcript["text"] or "[Transcript is empty]")

    except TranscriptsDisabled:
        print("Transcript status: Transcripts are disabled.")

    except NoTranscriptFound:
        print("Transcript status: No suitable transcript was found.")

    except Exception as e:
        print(f"Transcript retrieval failed: {e}")

    print("\n" + "=" * 80)
    print("VIDEO REPORT COMPLETE")
    print("=" * 80)


def main():
    """Process every URL in the list."""
    if not YOUTUBE_URLS:
        print("No YouTube URLs configured.")
        return

    total = len(YOUTUBE_URLS)

    for index, url in enumerate(YOUTUBE_URLS, start=1):
        print(f"\nVIDEO {index} OF {total}")
        process_video(url)

    print(f"\nFinished processing {total} video(s).")


if __name__ == "__main__":
    main()
