#!/usr/bin/env python3

import os
import json
import shutil
import glob
import re
import subprocess
import sys
import tempfile
import requests
import boto3
from datetime import datetime
from pathlib import Path
from typing import Optional, List
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse, FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import uvicorn
from dotenv import load_dotenv

# Optional imports with fallbacks
try:
    import openai
except ImportError:
    print("Warning: openai module not found. Some features may not work.")
    openai = None

try:
    import whisper
except ImportError:
    print("Warning: whisper module not found. Transcription features may not work.")
    whisper = None

try:
    import torch
except ImportError:
    print("Warning: torch module not found. Some AI features may not work.")
    torch = None

try:
    import numpy as np
except ImportError:
    print("Warning: numpy module not found. Some features may not work.")
    np = None

try:
    from PIL import Image
except ImportError:
    print("Warning: PIL module not found. Image processing features may not work.")
    Image = None

import io
import base64

# Load environment variables
load_dotenv()

# Initialize FastAPI app
app = FastAPI(title="Video Generator API", version="1.0.0")

# Configuration
app.config = {
    'UPLOAD_FOLDER': 'uploads',
    'TRANSCRIPTS_FOLDER': 'transcripts',
    'SEGMENTS_FOLDER': 'segments',
    'MAX_CONTENT_LENGTH': 16 * 1024 * 1024  # 16MB max file size
}

# Create directories if they don't exist
for folder in [app.config['UPLOAD_FOLDER'], app.config['TRANSCRIPTS_FOLDER'], app.config['SEGMENTS_FOLDER']]:
    os.makedirs(folder, exist_ok=True)

# Create static directory if it doesn't exist
static_dir = "static"
if not os.path.exists(static_dir):
    os.makedirs(static_dir, exist_ok=True)

# Mount static files only if directory exists
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")
else:
    print("Warning: static directory not found, static files will not be served")

# Templates
templates = Jinja2Templates(directory="templates")

# Pydantic models for request/response
class TranscribeRequest(BaseModel):
    audio_url: Optional[str] = None
    original_script: Optional[str] = None

class GenerateVideoRequest(BaseModel):
    video_name: str
    show_subtitles: bool = True
    selected_background: Optional[str] = None
    video_format: str = "landscape"  # landscape or portrait
    text_script: Optional[str] = None  # Add text script for correction

class HeygenAvatarRequest(BaseModel):
    source_video: str
    output_video: str
    num_segments: int = 3
    segment_length: int = 8

# Utility functions (same as Flask version)
def validate_supabase_url(url):
    """Validate Supabase URL format"""
    if not url:
        return False, "URL is required"
    
    # Check if it's a valid URL
    if not url.startswith(('http://', 'https://')):
        return False, "URL must start with http:// or https://"
    
    # Check if it's a Supabase URL
    if 'supabase.co' not in url:
        return False, "URL must be a Supabase URL (containing supabase.co)"
    
    return True, "URL is valid"

def test_url_accessibility(url):
    """Test if the URL is accessible"""
    try:
        response = requests.head(url, timeout=10)
        if response.status_code == 200:
            return True, "URL is accessible"
        else:
            return False, f"URL returned status code {response.status_code}"
    except requests.exceptions.RequestException as e:
        return False, f"Error accessing URL: {str(e)}"

def get_whisper_model():
    """Get the appropriate Whisper model based on available memory"""
    try:
        # Check available memory
        import psutil
        memory_gb = psutil.virtual_memory().total / (1024**3)
        
        if memory_gb >= 8:
            return "large-v3"
        elif memory_gb >= 4:
            return "medium"
        else:
            return "base"
    except:
        return "base"

def get_openai_client():
    """Get OpenAI client"""
    if openai is None:
        raise HTTPException(status_code=500, detail="OpenAI module not available")
    return openai.OpenAI(api_key=os.getenv('OPENAI_API_KEY'))

def allowed_file(filename):
    """Check if file extension is allowed"""
    ALLOWED_EXTENSIONS = {'mp3', 'wav', 'm4a', 'aac', 'ogg', 'flac'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_valid_audio_url(url):
    """Check if URL points to an audio file"""
    audio_extensions = ['.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac']
    return any(url.lower().endswith(ext) for ext in audio_extensions)

def download_audio_file(url):
    """Download audio file from URL"""
    try:
        response = requests.get(url, stream=True, timeout=30)
        response.raise_for_status()
        
        # Generate filename from URL
        filename = url.split('/')[-1]
        if not filename or '.' not in filename:
            filename = f"audio_{datetime.now().strftime('%Y%m%d_%H%M%S')}.mp3"
        
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        return filepath
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to download audio file: {str(e)}")

def convert_to_mp3(audio_path):
    """Convert audio file to MP3 if needed"""
    if audio_path.lower().endswith('.mp3'):
        return audio_path
    
    try:
        output_path = audio_path.rsplit('.', 1)[0] + '.mp3'
        subprocess.run(['ffmpeg', '-i', audio_path, '-acodec', 'libmp3lame', output_path], check=True)
        return output_path
    except subprocess.CalledProcessError:
        return audio_path

def text_to_speech(text, voice_id="nova"):
    """Convert text to speech using OpenAI TTS"""
    try:
        client = get_openai_client()
        
        response = client.audio.speech.create(
            model="tts-1",
            voice=voice_id,
            input=text
        )
        
        # Save the audio file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"tts_output_{timestamp}.mp3"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        with open(filepath, 'wb') as f:
            f.write(response.content)
        
        return filename, filepath
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {str(e)}")

def transcribe_audio(audio_path):
    """Transcribe audio using Whisper"""
    if whisper is None:
        raise HTTPException(status_code=500, detail="Whisper module not available. Please install it with: pip install openai-whisper")
    
    try:
        model_name = get_whisper_model()
        print(f"Using Whisper model: {model_name}")
        
        model = whisper.load_model(model_name)
        # Force word timestamps for better subtitle generation
        result = model.transcribe(audio_path, word_timestamps=True)
        
        # Defensive: Check if words are available, fallback if not
        if 'words' not in result:
            print("Warning: Whisper transcription result does not contain 'words'. Using segments only.")
            return result['segments'], []
        
        return result['segments'], result['words']
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Transcription failed: {str(e)}")

def create_audio_segments(sentence_segments, segment_duration=15):
    """Create audio segments from sentence segments"""
    segments = []
    current_segment = []
    current_duration = 0
    
    for sentence in sentence_segments:
        sentence_duration = sentence['end'] - sentence['start']
        
        if current_duration + sentence_duration <= segment_duration:
            current_segment.append(sentence)
            current_duration += sentence_duration
        else:
            if current_segment:
                segments.append({
                    'start_time': current_segment[0]['start'],
                    'end_time': current_segment[-1]['end'],
                    'text': ' '.join([s['text'] for s in current_segment]),
                    'duration': current_duration
                })
            
            current_segment = [sentence]
            current_duration = sentence_duration
    
    # Add the last segment
    if current_segment:
        segments.append({
            'start_time': current_segment[0]['start'],
            'end_time': current_segment[-1]['end'],
            'text': ' '.join([s['text'] for s in current_segment]),
            'duration': current_duration
        })
    
    return segments

def clean_json_block(raw):
    # Remove triple backticks and optional 'json' after them
    cleaned = re.sub(r'```json\s*', '', raw)
    cleaned = re.sub(r'```\s*$', '', cleaned)
    return cleaned.strip()

def generate_slide_json_content(segment_text, segment_index, segment_duration, segment_title=None, previous_format=None):
    """Generate slide JSON content using GPT-4"""
    client = get_openai_client()
    
    # Create content analysis prompt
    content_analysis_prompt = f"""
Analyze this transcript segment and provide a brief summary of the key topics and themes:

Transcript: "{segment_text}"

Provide a 1-2 sentence summary of the main topics discussed.
"""
    
    content_analysis_response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a content analyst. Provide brief, accurate summaries."},
            {"role": "user", "content": content_analysis_prompt}
        ],
        max_tokens=100,
        temperature=0.3
    )
    
    content_analysis = content_analysis_response.choices[0].message.content.strip()
    
    # Now generate the slide with contextual image prompt
    prompt = f'''
You are a presentation expert creating contextually relevant visual content.

Content Analysis:
{content_analysis}

Given the transcript segment below, create a JSON object with these fields:
- slide_number (integer)
- format (integer, 2-4, randomly selected but different from {previous_format})
- title (string)
- bullets (array of strings, each may contain <highlight> tags)
- image_prompt (string, MUST be contextually relevant to the content)

**CRITICAL IMAGE REQUIREMENTS:**
The image_prompt MUST directly represent the specific content of this transcript, NOT generic themes.

**Examples of contextual image prompts:**
- If content talks about neurons → "Detailed microscopic view of brain neurons and neural networks, scientific diagram showing dendrites, axons, and synapses, blue and white color scheme, professional medical illustration style, high resolution"
- If content talks about leadership → "Diverse group of professionals in a modern office meeting room, collaborative discussion around a conference table, leadership and teamwork atmosphere, professional business setting"
- If content talks about technology → "Modern technology workspace with computers, digital displays, and tech equipment, professional IT environment, contemporary office setting"
- If content talks about health → "Medical or healthcare setting with professionals, wellness environment, health-related equipment or symbols, professional medical atmosphere"

**RULES:**
1. Format must be 2, 3, or 4 (randomly selected)
2. If previous_format is {previous_format}, choose a different format
3. Image prompt MUST match the actual content, not be generic
4. Use professional, photorealistic style
5. Include specific elements from the transcript

Transcript: "{segment_text}"
Duration: {segment_duration:.2f} seconds
Title: {segment_title or f"Slide {segment_index+1}"}

Output only the JSON object, no commentary.
'''
    
    def try_parse_json(raw):
        try:
            cleaned = clean_json_block(raw)
            return json.loads(cleaned)
        except Exception:
            return None
    
    # Generate the slide
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": "You are a presentation content expert. Output only the JSON object, no commentary."},
            {"role": "user", "content": prompt}
        ],
        max_tokens=800,
        temperature=0.4
    )
    
    raw_json = response.choices[0].message.content.strip()
    slide_json = try_parse_json(raw_json)
    
    # If parsing fails, fix the JSON
    if slide_json is None:
        fix_prompt = f"Fix this JSON and return only the corrected JSON object, no commentary:\n{raw_json}"
        fix_response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a JSON fixer. Output only the corrected JSON object, no commentary."},
                {"role": "user", "content": fix_prompt}
            ],
            max_tokens=800,
            temperature=0.2
        )
        fixed_json = fix_response.choices[0].message.content.strip()
        slide_json = try_parse_json(fixed_json)
        if slide_json is None:
            raise Exception(f"Failed to parse/fix JSON for segment {segment_index}. Raw: {raw_json}")
    
    return slide_json

def extract_script_bullets(segment_text, max_bullets=5, max_words=6):
    # Split into sentences (simple split on . ! ?)
    sentences = re.split(r'[.!?]', segment_text)
    bullets = []
    seen = set()
    for sentence in sentences:
        phrase = ' '.join(sentence.strip().split()[:max_words])
        if phrase and phrase.lower() not in seen:
            bullets.append(phrase)
            seen.add(phrase.lower())
        if len(bullets) >= max_bullets:
            break
    return bullets

def create_segments_file(segments, output_path):
    """Create both slides.json and segments.json files"""
    try:
        # Create slides.json
        slides = []
        total_segments = len(segments)
        previous_format = None
        
        for i, segment in enumerate(segments):
            try:
                slide_json = generate_slide_json_content(
                    segment['text'], 
                    i, 
                    segment['duration'], 
                    f"Segment {i+1}", 
                    previous_format
                )
                
                slide_json['slide_number'] = i + 1
                slides.append(slide_json)
                previous_format = slide_json['format']
                
                print(f"Generated slide {i+1}/{total_segments}")
                
            except Exception as e:
                print(f"Error generating slide {i+1}: {e}")
                # Create a fallback slide
                fallback_slide = {
                    'slide_number': i + 1,
                    'format': 2,
                    'title': f"Segment {i+1}",
                    'bullets': extract_script_bullets(segment['text']),
                    'image_prompt': "Professional business meeting room with diverse professionals collaborating around a conference table, modern office environment"
                }
                slides.append(fallback_slide)
                previous_format = 2
        
        # Save slides.json
        slides_json_path = os.path.join(app.config['SEGMENTS_FOLDER'], 'slides.json')
        with open(slides_json_path, 'w', encoding='utf-8') as f:
            json.dump(slides, f, ensure_ascii=False, indent=2)
        
        # Create segments.json
        segments_data = {
            'segments': segments
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(segments_data, f, ensure_ascii=False, indent=2)
        
        print(f"✅ Created segments file: {output_path}")
        print(f"✅ Created slides file: {slides_json_path}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating segments file: {e}")
        return False

def format_time(seconds):
    """Format seconds to HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    seconds = seconds % 60
    milliseconds = int((seconds % 1) * 1000)
    seconds = int(seconds)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{milliseconds:03d}"

def create_srt_file(segments, output_path):
    """Create SRT file from segments"""
    with open(output_path, 'w', encoding='utf-8') as f:
        for i, segment in enumerate(segments, 1):
            # Whisper segments use 'start' and 'end', not 'start_time' and 'end_time'
            start_time = format_time(segment['start'])
            end_time = format_time(segment['end'])
            text = segment['text']
            
            f.write(f"{i}\n")
            f.write(f"{start_time} --> {end_time}\n")
            f.write(f"{text}\n\n")

def create_word_srt_from_segments(segments, output_path):
    """Create word-level SRT from segments when word timestamps are not available"""
    with open(output_path, 'w', encoding='utf-8') as f:
        word_index = 1
        for segment in segments:
            text = segment['text']
            words = text.split()
            segment_duration = segment['end'] - segment['start']
            
            if len(words) > 0:
                # Distribute words evenly across the segment duration
                word_duration = segment_duration / len(words)
                
                for i, word in enumerate(words):
                    word_start = segment['start'] + (i * word_duration)
                    word_end = word_start + word_duration
                    
                    start_time = format_time(word_start)
                    end_time = format_time(word_end)
                    
                    f.write(f"{word_index}\n")
                    f.write(f"{start_time} --> {end_time}\n")
                    f.write(f"{word}\n\n")
                    word_index += 1

def create_word_srt_file(word_segments, output_path):
    """Create word-level SRT file"""
    with open(output_path, 'w', encoding='utf-8') as f:
        for i, word in enumerate(word_segments, 1):
            start_time = format_time(word['start'])
            end_time = format_time(word['end'])
            text = word['text']
            
            f.write(f"{i}\n")
            f.write(f"{start_time} --> {end_time}\n")
            f.write(f"{text}\n\n")

def correct_srt_with_script(srt_file_path, original_script, output_srt_path):
    """Correct SRT file using ChatGPT by comparing with original script"""
    try:
        # Read the SRT file
        with open(srt_file_path, 'r', encoding='utf-8') as f:
            srt_content = f.read()
        
        # Prepare prompt for ChatGPT
        prompt = f"""
You are a transcription correction expert. I have an SRT subtitle file that was generated from audio transcription, but it contains some errors, especially for company names and proper nouns.

I also have the original script that contains the correct words.

Your task is to:
1. Compare the SRT content with the original script
2. Identify and correct any transcription errors
3. Replace incorrect words in the SRT with the correct words from the script
4. Maintain the exact same timing and format of the SRT file
5. Only change words that are clearly wrong, don't change correct words

Original Script:
{original_script}

SRT Content:
{srt_content}

Please return the corrected SRT content with the exact same format and timing, but with corrected words. Only output the corrected SRT content, no explanations.
"""
        
        # Call ChatGPT
        client = get_openai_client()
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a transcription correction expert. Correct SRT files by comparing with original scripts. Only output the corrected SRT content. Ensure the SRT file is complete and includes all timing blocks from start to finish."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=16000,
            temperature=0.1
        )
        
        corrected_srt = response.choices[0].message.content.strip()
        
        # Save the corrected SRT file
        with open(output_srt_path, 'w', encoding='utf-8') as f:
            f.write(corrected_srt)
        
        print(f"[SRT CORRECTION] Corrected SRT saved to: {output_srt_path}")
        return output_srt_path
        
    except Exception as e:
        print(f"[SRT CORRECTION ERROR] Failed to correct SRT: {str(e)}")
        # If correction fails, return the original file path
        return srt_file_path

def upload_to_s3(file_path, bucket_name=None, folder='processed/'):
    """Upload a file to S3 and return the public URL"""
    try:
        # Get bucket name from environment variable
        if bucket_name is None:
            bucket_name = os.getenv('S3_BUCKET_NAME', 'my-video-bucket')
        
        # Initialize S3 client with credentials from .env file
        s3_client = boto3.client(
            's3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        
        # Generate unique filename with timestamp
        filename = os.path.basename(file_path)
        name, ext = os.path.splitext(filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        s3_key = f"{folder}{name}_{timestamp}{ext}"
        
        # Upload file to S3 without ACL (bucket should be configured for public access)
        print(f"[S3] Uploading {file_path} to s3://{bucket_name}/{s3_key}")
        s3_client.upload_file(
            file_path, 
            bucket_name, 
            s3_key,
            ExtraArgs={
                'ContentType': 'video/mp4'
            }
        )
        
        # Return public URL
        s3_url = f"https://{bucket_name}.s3.amazonaws.com/{s3_key}"
        print(f"[S3] Upload successful: {s3_url}")
        return s3_url
        
    except Exception as e:
        print(f"[S3 ERROR] Failed to upload {file_path}: {e}")
        raise e

# FastAPI routes (converted from Flask routes)
@app.get("/", response_class=HTMLResponse)
async def index(request):
    """Main page"""
    # Get background images
    background_images = []
    if os.path.exists('background'):
        background_images = [f for f in os.listdir('background') if f.lower().endswith(('.jpg', '.png'))]
    
    return templates.TemplateResponse("index.html", {
        "request": request,
        "background_images": background_images
    })

@app.post("/api/transcribe")
async def api_transcribe(request: TranscribeRequest):
    """API endpoint for transcription"""
    try:
        audio_url = request.audio_url
        original_script = request.original_script
        
        if not audio_url:
            raise HTTPException(status_code=400, detail="Audio URL is required")
        
        # Validate URL
        is_valid, message = validate_supabase_url(audio_url)
        if not is_valid:
            raise HTTPException(status_code=400, detail=message)
        
        # Test URL accessibility
        is_accessible, message = test_url_accessibility(audio_url)
        if not is_accessible:
            raise HTTPException(status_code=400, detail=message)
        
        # Download audio file
        print(f"[API] Downloading audio from: {audio_url}")
        audio_path = download_audio_file(audio_url)
        
        # Convert to MP3 if needed
        audio_path = convert_to_mp3(audio_path)
        
        # Transcribe audio
        print("[API] Starting transcription...")
        result = transcribe_audio(audio_path)
        
        # Create word-level segments
        word_segments = []
        for segment in result['segments']:
            for word in segment['words']:
                word_segments.append({
                    'start': word['start'],
                    'end': word['end'],
                    'text': word['word'].strip()
                })
        
        # Create sentence-level segments
        sentence_segments = result['segments']
        
        # Create audio segments
        segments = create_audio_segments(sentence_segments)
        
        # Generate filenames
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_name = f"transcription_{timestamp}"
        
        # Create SRT files
        srt_filename = f"{base_name}.srt"
        word_srt_filename = f"{base_name}_words.srt"
        segments_filename = f"{base_name}_segments.json"
        
        srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], srt_filename)
        word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], word_srt_filename)
        segments_filepath = os.path.join(app.config['SEGMENTS_FOLDER'], segments_filename)
        
        # Create SRT files
        create_srt_file(sentence_segments, srt_filepath)
        create_word_srt_file(word_segments, word_srt_filepath)
        
        # Create segments file
        if not create_segments_file(segments, segments_filepath):
            raise HTTPException(status_code=500, detail="Failed to create segments file")
        
        # Correct SRT if original script provided
        if original_script:
            print("[API] Correcting SRT with original script...")
            corrected_srt_filename = f"{base_name}_corrected.srt"
            corrected_word_srt_filename = f"{base_name}_words_corrected.srt"
            
            corrected_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_srt_filename)
            corrected_word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_word_srt_filename)
            
            # Correct both SRT files
            correct_srt_with_script(srt_filepath, original_script, corrected_srt_filepath)
            correct_srt_with_script(word_srt_filepath, original_script, corrected_word_srt_filepath)
            
            # Update file paths to use corrected versions
            srt_filepath = corrected_srt_filepath
            word_srt_filepath = corrected_word_srt_filepath
            srt_filename = corrected_srt_filename
            word_srt_filename = corrected_word_srt_filename
        
        # Get background images for response
        background_images = []
        if os.path.exists('background'):
            background_images = [f for f in os.listdir('background') if f.lower().endswith(('.jpg', '.png'))]
        
        return {
            'success': True,
            'message': f'Processing complete! Files: {srt_filename}, {word_srt_filename}, {segments_filename}',
            'files': {
                'srt': srt_filename,
                'word_srt': word_srt_filename,
                'segments': segments_filename
            },
            'background_images': background_images,
            'download_urls': {
                'srt': f'/download/{srt_filename}',
                'word_srt': f'/download/{word_srt_filename}',
                'segments': f'/download/{segments_filename}'
            }
        }
        
    except Exception as e:
        print(f"[API ERROR] {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/health")
async def api_health():
    """Health check endpoint"""
    return {"status": "healthy", "timestamp": datetime.now().isoformat()}

@app.get("/download/{filename}")
async def download_srt(filename: str):
    """Download SRT or JSON files"""
    file_path = os.path.join(app.config['TRANSCRIPTS_FOLDER'], filename)
    
    if not os.path.exists(file_path):
        # Try segments folder
        file_path = os.path.join(app.config['SEGMENTS_FOLDER'], filename)
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(file_path, filename=filename)

@app.get("/download_markdown/{filename}")
async def download_markdown(filename: str):
    """Download markdown files"""
    file_path = os.path.join(app.config['TRANSCRIPTS_FOLDER'], filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(file_path, filename=filename)

@app.get("/generate_video/{filename}")
async def generate_video(filename: str):
    """Generate video from processed files"""
    try:
        # Find the segments file
        segments_file = os.path.join(app.config['SEGMENTS_FOLDER'], f"{filename}_segments.json")
        if not os.path.exists(segments_file):
            raise HTTPException(status_code=404, detail="Segments file not found")
        
        # Find corresponding files
        word_srt_file = os.path.join(app.config['TRANSCRIPTS_FOLDER'], f"{filename}_words.srt")
        corrected_word_srt_file = os.path.join(app.config['TRANSCRIPTS_FOLDER'], f"{filename}_words_corrected.srt")
        slides_file = os.path.join(app.config['SEGMENTS_FOLDER'], 'slides.json')
        
        # Use corrected SRT if it exists, otherwise use original
        if os.path.exists(corrected_word_srt_file):
            word_srt_file = corrected_word_srt_file
            print(f"[VIDEO GENERATION] Using corrected SRT: {corrected_word_srt_file}")
        else:
            print(f"[VIDEO GENERATION] Using original SRT: {word_srt_file}")
        
        # Check if required files exist
        if not os.path.exists(word_srt_file):
            raise HTTPException(status_code=404, detail=f"Word SRT file not found: {word_srt_file}")
        if not os.path.exists(slides_file):
            raise HTTPException(status_code=404, detail=f"Slides file not found: {slides_file}")
        
        # Find audio file
        audio_files = glob.glob(os.path.join(app.config['UPLOAD_FOLDER'], f"{filename}.*"))
        if not audio_files:
            raise HTTPException(status_code=404, detail="Audio file not found")
        
        audio_file = audio_files[0]
        
        # Initialize video generator
        from video_generator import VideoGenerator
        video_gen = VideoGenerator(
            segments_folder=app.config['SEGMENTS_FOLDER'],
            transcripts_folder=app.config['TRANSCRIPTS_FOLDER'],
            font_folder='circular-std-font-family'
        )
        
        # Generate video
        output_video = os.path.join(app.config['UPLOAD_FOLDER'], f"{filename}_video.mp4")
        video_gen.generate_video(segments_file, word_srt_file, audio_file, output_video, show_subtitles=True)
        
        return {
            'success': True,
            'message': 'Video generated successfully',
            'video_file': os.path.basename(output_video),
            'download_url': f'/download_video/{os.path.basename(output_video)}'
        }
        
    except Exception as e:
        print(f"[VIDEO GENERATION ERROR] {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/process_and_generate_video")
async def process_and_generate_video(request: GenerateVideoRequest):
    """Process audio and generate video in one step"""
    try:
        video_name = request.video_name.strip()
        show_subtitles = request.show_subtitles
        selected_background = request.selected_background
        video_format = request.video_format
        text_script = request.text_script  # Get text script for processing
        
        # Validate video name
        if not video_name:
            raise HTTPException(status_code=400, detail="Video name is required")
        
        # Sanitize video name
        video_name = re.sub(r'[^a-zA-Z0-9_]', '_', video_name)
        if not video_name:
            raise HTTPException(status_code=400, detail="Invalid video name")
        
        print(f"[COMBINED API] Starting combined process for video: {video_name}")
        
        # Step 1: Process text script if provided
        using_tts = False
        if text_script:
            # Convert text to speech using ElevenLabs
            print(f"[COMBINED API] Converting text to speech: {text_script[:100]}...")
            filename, filepath = text_to_speech(text_script)
            print(f"[COMBINED API] Text-to-speech completed: {filepath}")
            using_tts = True
        else:
            # Find the most recent segments file for existing audio
            segments_files = glob.glob(os.path.join(app.config['SEGMENTS_FOLDER'], '*_segments.json'))
            if not segments_files:
                raise HTTPException(status_code=400, detail="No processed audio files found. Please provide a text script or process an audio file first.")
            
            # Get the most recent segments file
            segments_file = max(segments_files, key=os.path.getctime)
            base_name = os.path.basename(segments_file).replace('_segments.json', '')
            
            print(f"[COMBINED API] Using existing segments file: {segments_file}")
            print(f"[COMBINED API] Base name: {base_name}")
            
            # Find corresponding files
            word_srt_file = os.path.join(app.config['TRANSCRIPTS_FOLDER'], f"{base_name}_words.srt")
            corrected_word_srt_file = os.path.join(app.config['TRANSCRIPTS_FOLDER'], f"{base_name}_words_corrected.srt")
            slides_file = os.path.join(app.config['SEGMENTS_FOLDER'], 'slides.json')
            
            # Use corrected SRT if it exists, otherwise use original
            if os.path.exists(corrected_word_srt_file):
                word_srt_file = corrected_word_srt_file
                print(f"[COMBINED API] Using corrected SRT: {corrected_word_srt_file}")
            else:
                print(f"[COMBINED API] Using original SRT: {word_srt_file}")
            
            # Check if required files exist
            if not os.path.exists(word_srt_file):
                raise HTTPException(status_code=400, detail=f"Word SRT file not found: {word_srt_file}")
            if not os.path.exists(slides_file):
                raise HTTPException(status_code=400, detail=f"Slides file not found: {slides_file}")
            
            # Find audio file
            audio_files = glob.glob(os.path.join(app.config['UPLOAD_FOLDER'], f"{base_name}.*"))
            if not audio_files:
                raise HTTPException(status_code=400, detail="Audio file not found")
            
            audio_file = audio_files[0]
            
            # Clean up old generated images
            if os.path.exists('generated_images_ideogram'):
                shutil.rmtree('generated_images_ideogram')
            os.makedirs('generated_images_ideogram', exist_ok=True)
            
            # Run Ideogram image generation
            try:
                result = subprocess.run(['python3', 'generate_images_ideogram_optimized.py'],
                                      capture_output=True, text=True, timeout=300)
                if result.returncode == 0:
                    print("[COMBINED API] Ideogram image generation completed successfully")
                else:
                    print(f"[COMBINED API WARN] Ideogram image generation failed: {result.stderr}")
            except Exception as e:
                print(f"[COMBINED API WARN] Could not run Ideogram image generation: {e}")
            
            # Add highlights
            try:
                result = subprocess.run(['python3', 'gpt_highlight_bullets.py'],
                                      capture_output=True, text=True, timeout=60)
                if result.returncode == 0:
                    print("[COMBINED API] Highlights added successfully")
                else:
                    print(f"[COMBINED API WARN] Highlight script failed: {result.stderr}")
            except Exception as e:
                print(f"[COMBINED API WARN] Could not run highlight script: {e}")
            
            # Initialize video generator based on format
            if video_format == 'portrait':
                # Use EnhancedVideoGenerator for portrait mode
                from portrait_integration import EnhancedVideoGenerator
                video_gen = EnhancedVideoGenerator(
                    segments_folder=app.config['SEGMENTS_FOLDER'],
                    transcripts_folder=app.config['TRANSCRIPTS_FOLDER'],
                    font_folder='circular-std-font-family',
                    portrait_mode=True
                )
                print(f"[COMBINED API] Using portrait mode: {video_gen.width}x{video_gen.height}")
            else:
                # Use regular VideoGenerator for landscape mode
                video_gen = VideoGenerator(
                    segments_folder=app.config['SEGMENTS_FOLDER'],
                    transcripts_folder=app.config['TRANSCRIPTS_FOLDER'],
                    font_folder='circular-std-font-family'
                )
                print(f"[COMBINED API] Using landscape mode: {video_gen.width}x{video_gen.height}")
            
            # Generate video with custom name
            output_video = os.path.join(app.config['UPLOAD_FOLDER'], f"{video_name}.mp4")
            video_gen.generate_video(segments_file, word_srt_file, audio_file, output_video, 
                                   show_subtitles=show_subtitles, selected_background=selected_background)
            
            print(f"[COMBINED API] Video generated successfully: {output_video}")
            
            # Upload to S3
            print(f"[COMBINED API] Uploading video to S3...")
            try:
                s3_url = upload_to_s3(output_video)
                print(f"[COMBINED API] Video uploaded to S3: {s3_url}")
            except Exception as e:
                print(f"[COMBINED API] S3 upload failed: {e}")
                s3_url = None
            
            return {
                'success': True,
                'video_filename': os.path.basename(output_video),
                'local_path': output_video,
                's3_url': s3_url,
                'message': 'Complete video generated and uploaded successfully'
            }
        
        # Handle text script processing (like original Flask app)
        if using_tts:
            # Transcribe the generated audio for accurate subtitles
            print(f"[COMBINED API] Transcribing generated audio for subtitles...")
            sentence_segments, word_segments = transcribe_audio(filepath)
            
            # Create simple segments from the original text for slide generation
            # Split text into sentences for better slide generation
            sentences = re.split(r'[.!?]+', text_script)
            sentences = [s.strip() for s in sentences if s.strip()]
            
            # Create sentence segments with estimated timing (assuming ~3 seconds per sentence)
            slide_sentence_segments = []
            current_time = 0
            for sentence in sentences:
                # Estimate duration based on sentence length (roughly 3-5 seconds per sentence)
                estimated_duration = max(3, len(sentence.split()) * 0.3)  # ~0.3 seconds per word
                slide_sentence_segments.append({
                    'start': current_time,
                    'end': current_time + estimated_duration,
                    'start_time': current_time,  # Add required fields for video generator
                    'end_time': current_time + estimated_duration,
                    'text': sentence,
                    'duration': estimated_duration
                })
                current_time += estimated_duration
            
            # Create SRT files
            srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences.srt"
            srt_path = os.path.join(app.config['TRANSCRIPTS_FOLDER'], srt_filename)
            create_srt_file(sentence_segments, srt_path)
            
            word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words.srt"
            word_srt_path = os.path.join(app.config['TRANSCRIPTS_FOLDER'], word_srt_filename)
            
            # Use word segments if available, otherwise create from sentence segments
            if word_segments:
                create_word_srt_file(word_segments, word_srt_path)
            else:
                print("[COMBINED API] Creating word SRT from sentence segments...")
                create_word_srt_from_segments(sentence_segments, word_srt_path)
            
            # Create segments file for slide generation
            segments_filename = f"{filename.rsplit('.', 1)[0]}_segments.json"
            segments_path = os.path.join(app.config['SEGMENTS_FOLDER'], segments_filename)
            create_segments_file(slide_sentence_segments, segments_path)
            
            print(f"[COMBINED API] Created files:")
            print(f"  - SRT: {srt_path}")
            print(f"  - Word SRT: {word_srt_path}")
            print(f"  - Segments: {segments_path}")
            
            # Clean up old generated images
            if os.path.exists('generated_images_ideogram'):
                shutil.rmtree('generated_images_ideogram')
            os.makedirs('generated_images_ideogram', exist_ok=True)
            
            # Run Ideogram image generation
            try:
                result = subprocess.run(['python3', 'generate_images_ideogram_optimized.py'],
                                      capture_output=True, text=True, timeout=300)
                if result.returncode == 0:
                    print("[COMBINED API] Ideogram image generation completed successfully")
                else:
                    print(f"[COMBINED API WARN] Ideogram image generation failed: {result.stderr}")
            except Exception as e:
                print(f"[COMBINED API WARN] Could not run Ideogram image generation: {e}")
            
            # Add highlights
            try:
                result = subprocess.run(['python3', 'gpt_highlight_bullets.py'],
                                      capture_output=True, text=True, timeout=60)
                if result.returncode == 0:
                    print("[COMBINED API] Highlights added successfully")
                else:
                    print(f"[COMBINED API WARN] Highlight script failed: {result.stderr}")
            except Exception as e:
                print(f"[COMBINED API WARN] Could not run highlight script: {e}")
            
            # Initialize video generator based on format
            if video_format == 'portrait':
                # Use EnhancedVideoGenerator for portrait mode
                from portrait_integration import EnhancedVideoGenerator
                video_gen = EnhancedVideoGenerator(
                    segments_folder=app.config['SEGMENTS_FOLDER'],
                    transcripts_folder=app.config['TRANSCRIPTS_FOLDER'],
                    font_folder='circular-std-font-family',
                    portrait_mode=True
                )
                print(f"[COMBINED API] Using portrait mode: {video_gen.width}x{video_gen.height}")
            else:
                # Use regular VideoGenerator for landscape mode
                video_gen = VideoGenerator(
                    segments_folder=app.config['SEGMENTS_FOLDER'],
                    transcripts_folder=app.config['TRANSCRIPTS_FOLDER'],
                    font_folder='circular-std-font-family'
                )
                print(f"[COMBINED API] Using landscape mode: {video_gen.width}x{video_gen.height}")
            
            # Generate video with custom name
            output_video = os.path.join(app.config['UPLOAD_FOLDER'], f"{video_name}.mp4")
            video_gen.generate_video(segments_path, word_srt_path, filepath, output_video, 
                                   show_subtitles=show_subtitles, selected_background=selected_background)
            
            print(f"[COMBINED API] Video generated successfully: {output_video}")
            
            # Upload to S3
            print(f"[COMBINED API] Uploading video to S3...")
            try:
                s3_url = upload_to_s3(output_video)
                print(f"[COMBINED API] Video uploaded to S3: {s3_url}")
            except Exception as e:
                print(f"[COMBINED API] S3 upload failed: {e}")
                s3_url = None
            
            return {
                'success': True,
                'video_filename': os.path.basename(output_video),
                'local_path': output_video,
                's3_url': s3_url,
                'message': 'Complete video generated and uploaded successfully from text script'
            }
        
    except Exception as e:
        print(f"[COMBINED API ERROR] {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate_video_api")
async def generate_video_api(request: GenerateVideoRequest):
    """Generate video using the last processed audio file and its presentation.md"""
    try:
        video_name = request.video_name.strip()
        show_subtitles = request.show_subtitles
        selected_background = request.selected_background
        
        # Validate video name
        if not video_name:
            raise HTTPException(status_code=400, detail="Video name is required")
        
        # Sanitize video name
        video_name = re.sub(r'[^a-zA-Z0-9_]', '_', video_name)
        if not video_name:
            raise HTTPException(status_code=400, detail="Invalid video name")
        
        # Find the most recent segments file
        segments_files = glob.glob(os.path.join(app.config['SEGMENTS_FOLDER'], '*_segments.json'))
        if not segments_files:
            raise HTTPException(status_code=400, detail="No processed audio files found. Please process an audio file first.")
        
        # Get the most recent segments file
        segments_file = max(segments_files, key=os.path.getctime)
        base_name = os.path.basename(segments_file).replace('_segments.json', '')
        
        print(f"[API DEBUG] Using segments file: {segments_file}")
        print(f"[API DEBUG] Base name: {base_name}")
        
        # Find corresponding files
        word_srt_file = os.path.join(app.config['TRANSCRIPTS_FOLDER'], f"{base_name}_words.srt")
        corrected_word_srt_file = os.path.join(app.config['TRANSCRIPTS_FOLDER'], f"{base_name}_words_corrected.srt")
        slides_file = os.path.join(app.config['SEGMENTS_FOLDER'], 'slides.json')
        
        # Use corrected SRT if it exists, otherwise use original
        if os.path.exists(corrected_word_srt_file):
            word_srt_file = corrected_word_srt_file
            print(f"[API DEBUG] Using corrected SRT: {corrected_word_srt_file}")
        else:
            print(f"[API DEBUG] Using original SRT: {word_srt_file}")
        
        # Check if required files exist
        if not os.path.exists(word_srt_file):
            raise HTTPException(status_code=400, detail=f"Word SRT file not found: {word_srt_file}")
        if not os.path.exists(slides_file):
            raise HTTPException(status_code=400, detail=f"Slides file not found: {slides_file}")
        
        # Find audio file
        audio_files = glob.glob(os.path.join(app.config['UPLOAD_FOLDER'], f"{base_name}.*"))
        if not audio_files:
            raise HTTPException(status_code=400, detail="Audio file not found")
        
        audio_file = audio_files[0]
        
        # Clean up old generated images
        if os.path.exists('generated_images_ideogram'):
            shutil.rmtree('generated_images_ideogram')
        os.makedirs('generated_images_ideogram', exist_ok=True)
        
        # Run optimized Ideogram image generation
        try:
            result = subprocess.run(['venv/bin/python', 'generate_images_ideogram_optimized.py'],
                                  capture_output=True, text=True, timeout=300)
            if result.returncode == 0:
                print("[API DEBUG] Optimized Ideogram image generation completed successfully")
            else:
                print(f"[API WARN] Optimized Ideogram image generation failed: {result.stderr}")
        except Exception as e:
            print(f"[API WARN] Could not run optimized Ideogram image generation: {e}")
        
        # Add highlights
        try:
            result = subprocess.run(['python3', 'gpt_highlight_bullets.py'],
                                  capture_output=True, text=True, timeout=60)
            if result.returncode == 0:
                print("[API DEBUG] Highlights added successfully")
            else:
                print(f"[API WARN] Highlight script failed: {result.stderr}")
        except Exception as e:
            print(f"[API WARN] Could not run highlight script: {e}")
        
        # Initialize video generator
        from video_generator import VideoGenerator
        video_gen = VideoGenerator(
            segments_folder=app.config['SEGMENTS_FOLDER'],
            transcripts_folder=app.config['TRANSCRIPTS_FOLDER'],
            font_folder='circular-std-font-family'
        )
        
        # Generate video
        output_video = os.path.join(app.config['UPLOAD_FOLDER'], f"{video_name}.mp4")
        video_gen.generate_video(segments_file, word_srt_file, audio_file, output_video, 
                               show_subtitles=show_subtitles, selected_background=selected_background)
        
        return {
            'success': True,
            'message': 'Video generated successfully',
            'video_file': os.path.basename(output_video),
            'download_url': f'/download_video/{os.path.basename(output_video)}'
        }
        
    except Exception as e:
        print(f"[API ERROR] {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/heygen_avatar")
async def heygen_avatar_api(request: HeygenAvatarRequest):
    """Replace segments in video with HeyGen avatar videos"""
    try:
        source_video = request.source_video
        output_video = request.output_video
        num_segments = request.num_segments
        segment_length = request.segment_length
        
        # Validate inputs
        if not source_video or not output_video:
            raise HTTPException(status_code=400, detail="Source video and output video names are required")
        
        # Check if source video exists
        source_path = os.path.join(app.config['UPLOAD_FOLDER'], source_video)
        if not os.path.exists(source_path):
            raise HTTPException(status_code=400, detail=f"Source video not found: {source_path}")
        
        print(f"[HEYGEN AVATAR] Processing video: {source_video}")
        print(f"[HEYGEN AVATAR] Output video: {output_video}")
        print(f"[HEYGEN AVATAR] Segments: {num_segments}, Length: {segment_length}s")
        
        # Import HeyGen integration functions
        try:
            from heygen_avatar_integration import get_spaced_segments, replace_segments_with_heygen
        except ImportError as e:
            raise HTTPException(status_code=500, detail=f"HeyGen integration module not available: {str(e)}")
        
        # Get video duration and create spaced segments
        import moviepy.editor as mpy
        video = mpy.VideoFileClip(source_path)
        duration = video.duration
        video.close()
        
        print(f"[HEYGEN AVATAR] Video duration: {duration}s")
        
        # Create spaced segments for HeyGen replacement
        heygen_segments = get_spaced_segments(duration, num_segments, segment_length)
        print(f"[HEYGEN AVATAR] Created {len(heygen_segments)} segments: {heygen_segments}")
        
        # Replace segments with HeyGen avatars
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_video)
        print(f"[HEYGEN AVATAR] Starting segment replacement...")
        
        replace_segments_with_heygen(source_path, heygen_segments, output_path)
        
        print(f"[HEYGEN AVATAR] Video processing completed: {output_path}")
        
        return {
            "success": True,
            "message": "HeyGen avatar video generated successfully",
            "output_video": output_video,
            "segments": heygen_segments
        }
        
    except Exception as e:
        print(f"[HEYGEN AVATAR] Error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"HeyGen avatar processing failed: {str(e)}")

@app.get("/download_video/{filename}")
async def download_video(filename: str):
    """Download generated video files"""
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Video file not found")
    
    return FileResponse(file_path, filename=filename, media_type='video/mp4')

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='FastAPI Video Generator')
    parser.add_argument('--host', default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--port', type=int, default=8000, help='Port to bind to')
    parser.add_argument('--reload', action='store_true', help='Enable auto-reload')
    
    args = parser.parse_args()
    
    print(f"Starting FastAPI server on {args.host}:{args.port}")
    print("API documentation available at: http://localhost:8000/docs")
    
    uvicorn.run(
        app, 
        host=args.host, 
        port=args.port,
        reload=args.reload
    ) 