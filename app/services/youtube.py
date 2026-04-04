from youtube_transcript_api import YouTubeTranscriptApi
import re
import logging

logger = logging.getLogger(__name__)

def extract_video_id(url: str) -> str:
    """
    Extracts the video-id from a YouTube URL.
    Supports formats like youtube.com/watch?v=, youtu.be/, etc.
    """
    patterns = [
        r"(?:v=|\/)([0-9A-Za-z_-]{11}).*",
        r"youtu\.be\/([0-9A-Za-z_-]{11})"
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def get_youtube_transcript(url: str) -> dict:
    """
    Gets the transcript of a YouTube video given its URL.
    Returns a dictionary with 'text', 'title', and 'metadata'.
    """
    video_id = extract_video_id(url)
    if not video_id:
        logger.error(f"Could not extract video ID from URL: {url}")
        return {"error": "Invalid YouTube URL format."}
        
    try:
        logger.info(f"Fetching transcript for video ID: {video_id}")
        
        # Get transcripts (trying English and then any other available)
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=['en', 'en-US', 'en-GB'])
        
        # Join pieces of transcript
        full_text = " ".join([chunk['text'] for chunk in transcript_list])
        
        return {
            "text": full_text,
            "title": f"YouTube Video: {video_id}",
            "video_id": video_id,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "metadata": {
                "source": "YouTube",
                "video_id": video_id
            }
        }
        
    except Exception as e:
        logger.exception(f"Unexpected error getting transcript for {video_id}: {e}")
        return {"error": f"YouTube transcript extraction failed: {str(e)}"}
