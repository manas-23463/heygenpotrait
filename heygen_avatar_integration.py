import os
import tempfile
import moviepy.editor as mpy
from dotenv import load_dotenv
import requests
import random
import json
import time
import boto3
from typing import Optional

# Import your existing transcription function
from app_fastapi import transcribe_audio

# Load Heygen API key from .env
load_dotenv()
HEYGEN_API_KEY = os.getenv("HEYGEN_API_KEY")
HEYGEN_API_URL = "https://api.heygen.com/v2/video/generate"  # Replace with actual endpoint if different

# Load AWS credentials and bucket info from .env
load_dotenv()
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_DEFAULT_REGION = os.getenv("AWS_DEFAULT_REGION")
S3_BUCKET_NAME = os.getenv("S3_BUCKET_NAME")

# S3 upload function for audio
def upload_audio_to_s3(audio_path: str, filename: str) -> Optional[str]:
    try:
        s3 = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_DEFAULT_REGION
        )
        s3.upload_file(audio_path, S3_BUCKET_NAME, filename, ExtraArgs={'ContentType': 'audio/mp3'})
        return f"https://{S3_BUCKET_NAME}.s3.{AWS_DEFAULT_REGION}.amazonaws.com/{filename}"
    except Exception as e:
        print(f"Error uploading audio to S3: {e}")
        return None

def upload_background_to_s3(local_path: str, s3_filename: str) -> Optional[str]:
    try:
        s3 = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_DEFAULT_REGION
        )
        s3.upload_file(local_path, S3_BUCKET_NAME, s3_filename, ExtraArgs={'ContentType': 'image/jpeg'})
        return f"https://{S3_BUCKET_NAME}.s3.{AWS_DEFAULT_REGION}.amazonaws.com/{s3_filename}"
    except Exception as e:
        print(f"Error uploading background to S3: {e}")
        return None

AVATAR_IDS = [
    "6c9b7aff7fe642f0bb0f6ddf26fadd3b",  # Example real Heygen avatar ID
    # Add more avatar IDs as needed
]
VOICE_IDS = [
    "2d5b0e6cf36f460aa7fc47e3eee4ba54",  # Example voice ID
    # Add more voice IDs as needed
]
AVATAR_STYLES = ["circle", "closeUp", "full", "normal", "voiceOnly"] # Example styles

def extract_video_segment(source_path, start, end, out_path):
    """Extract a segment from a video using moviepy."""
    video = mpy.VideoFileClip(source_path).subclip(start, end)
    video.write_videofile(out_path, codec="libx264", audio_codec="aac", verbose=False, logger=None)
    return out_path

def transcribe_segment(audio_path):
    """Transcribe audio using your existing function."""
    sentence_segments, _ = transcribe_audio(audio_path)
    # Join all sentences for this segment
    return " ".join([seg['text'] for seg in sentence_segments])

def generate_heygen_video(text, out_path, audio_url=None):
    """Call Heygen API to generate avatar video from text or audio. Polls for completion."""
    headers = {
        "X-Api-Key": HEYGEN_API_KEY,
        "Content-Type": "application/json"
    }
    avatar_id = random.choice(AVATAR_IDS)
    voice_id = random.choice(VOICE_IDS)
    avatar_style = "normal"  # Always use 'normal' to allow background to cover the whole screen
    video_width = 1080
    video_height = 1920
    background_image = background_s3_url
    # If audio_url is provided, use it for Heygen input
    if audio_url:
        voice_section = {
            "type": "audio",
            "audio_url": audio_url
        }
    else:
        voice_section = {
            "type": "text",
            "input_text": text,
            "voice_id": voice_id
        }
    payload = {
        "video_inputs": [
            {
                "character": {
                    "type": "avatar",
                    "avatar_id": avatar_id,
                    "avatar_style": avatar_style
                },
                "voice": voice_section,
                "background": {
                    "type": "image",
                    "url": background_image
                }
            }
        ],
        "dimension": {
            "width": video_width,
            "height": video_height  # Portrait
        }
    }
    print("[Heygen] Submitting video generation request...")
    response = requests.post(HEYGEN_API_URL, data=json.dumps(payload), headers=headers)
    try:
        response.raise_for_status()
    except requests.HTTPError:
        print("Heygen API error:", response.status_code, response.text)
        raise
    video_id = response.json().get("data", {}).get("video_id")
    if not video_id:
        raise Exception("No video_id in Heygen API response")
    print(f"[Heygen] Submitted. Video ID: {video_id}. Polling for completion...")
    # Poll for video status
    status_url = f"https://api.heygen.com/v1/video_status.get?video_id={video_id}"
    video_url = None
    for attempt in range(60):  # Poll up to 5 minutes
        status_resp = requests.get(status_url, headers={"X-Api-Key": HEYGEN_API_KEY})
        try:
            status_resp.raise_for_status()
        except requests.HTTPError:
            print("Heygen status error:", status_resp.status_code, status_resp.text)
            raise
        status_data = status_resp.json()
        print(f"[Heygen] Poll response (attempt {attempt+1}):", status_data)  # Debug print
        video_url = status_data.get("data", {}).get("video_url")
        if video_url:
            print(f"[Heygen] Video ready! Downloading from {video_url}")
            break
        print(f"[Heygen] Not ready yet (attempt {attempt+1}/60). Waiting 5s...")
        time.sleep(5)
    if not video_url:
        raise Exception("Heygen video not ready after polling.")
    r = requests.get(video_url)
    with open(out_path, "wb") as f:
        f.write(r.content)
    print(f"[Heygen] Video saved to {out_path}")
    return out_path

def get_spaced_segments(duration, num_segments=3, segment_length=8):
    interval = duration / (num_segments + 1)
    segments = []
    for i in range(1, num_segments + 1):
        start = max(0, i * interval - segment_length / 2)
        end = min(start + segment_length, duration)
        if end > duration:
            start = duration - segment_length
            end = duration
        if start < end and start < duration:
            segments.append((start, end))
    return segments

# Example heygen_segments with 4 segments
heygen_segments = [
    (12, 26),
    (55, 66),
    (80, 95),
    (120, 135)
]

# ... before replace_segments_with_heygen is called ...
background_s3_url = upload_background_to_s3("background/6.jpg", "heygen_backgrounds/6.jpg")

def replace_segments_with_heygen(source_video, heygen_segments, output_path):
    video = mpy.VideoFileClip(source_video)
    clips = []
    last_end = 0

    for idx, (start, end) in enumerate(heygen_segments):
        # 1. Add original video before this segment
        if start > last_end:
            clips.append(video.subclip(last_end, start))

        # 2. Extract segment as temp file
        with tempfile.TemporaryDirectory() as tmpdir:
            seg_path = os.path.join(tmpdir, f"seg_{idx}.mp4")
            extract_video_segment(source_video, start, end, seg_path)

            # 3. Extract and save audio from segment
            segment = mpy.VideoFileClip(seg_path)
            audio_path = seg_path.replace('.mp4', '.mp3')
            segment.audio.write_audiofile(audio_path)

            # 4. Upload audio to S3 and get URL
            audio_s3_url = upload_audio_to_s3(audio_path, f"heygen_audio/seg_{idx}.mp3")

            # 5. Transcribe segment (optional, for reference)
            transcript = transcribe_segment(seg_path)

            # 6. Generate Heygen video using audio_url
            heygen_path = os.path.join(tmpdir, f"heygen_{idx}.mp4")
            generate_heygen_video(transcript, heygen_path, audio_url=audio_s3_url)

            # 7. Add Heygen video to timeline (with original audio, if desired)
            heygen_clip = mpy.VideoFileClip(heygen_path)
            segment_duration = end - start
            if heygen_clip.duration > segment_duration:
                heygen_clip = heygen_clip.subclip(0, segment_duration)
            elif heygen_clip.duration < segment_duration:
                freeze = heygen_clip.to_ImageClip(duration=(segment_duration - heygen_clip.duration))
                heygen_clip = mpy.concatenate_videoclips([heygen_clip, freeze])
            clips.append(heygen_clip)

        last_end = end

    # 8. Add the rest of the original video
    if last_end < video.duration:
        clips.append(video.subclip(last_end, video.duration))

    # 9. Concatenate all clips
    final = mpy.concatenate_videoclips(clips, method="compose")
    final.write_videofile(output_path, codec="libx264", audio_codec="aac")

# Example usage:
if __name__ == "__main__":
    print("""
    To execute:
    1. Place your source video at uploads/finaloutput.mp4 (or update the path in the script).
    2. Set your Heygen API key in the .env file as HEYGEN_API_KEY=your_actual_key.
    3. Optionally, add more avatar IDs and voice IDs to the AVATAR_IDS and VOICE_IDS lists.
    4. Run: python3 heygen_avatar_integration.py
    The output will be saved as final_with_heygen.mp4 in the current directory.
    """)
    source = "uploads/video23.mp4"
    output = "finalvideo23.mp4"
    video = mpy.VideoFileClip(source)
    duration = video.duration
    if duration >= 120:
        heygen_segments = get_spaced_segments(duration, num_segments=4, segment_length=duration / 8)
    else:
        heygen_segments = get_spaced_segments(duration, num_segments=3, segment_length=min(8, duration / 6))
    replace_segments_with_heygen(source, heygen_segments, output) 