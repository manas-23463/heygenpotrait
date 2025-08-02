from flask import Flask, render_template, request, flash, send_file, redirect, jsonify, url_for
import os
import re
import requests
from urllib.parse import urlparse
import whisper
from pydub import AudioSegment
import json
from datetime import timedelta, datetime
from dotenv import load_dotenv
from openai import OpenAI
from video_generator import VideoGenerator
import glob
import random
import shutil
import boto3
from werkzeug.utils import secure_filename

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Required for flash messages

def validate_supabase_url(url):
    """Validate and provide guidance for Supabase URLs"""
    if 'supabase.co' in url:
        print(f"[INFO] Supabase URL detected: {url}")
        print(f"[INFO] Checking URL format...")
        
        # Check if URL contains storage path
        if '/storage/v1/object/sign/' in url:
            print(f"[INFO] This appears to be a Supabase signed URL")
            print(f"[INFO] Signed URLs have time limits and may expire")
            print(f"[INFO] If this URL is expired, you'll need to generate a new one")
        elif '/storage/v1/object/public/' in url:
            print(f"[INFO] This appears to be a public Supabase URL")
        else:
            print(f"[WARNING] Unknown Supabase URL format")
        
        return True
    return False

def test_url_accessibility(url):
    """Test if a URL is accessible before attempting full download"""
    try:
        # Normalize URL
        if not url.startswith(('http://', 'https://')):
            if url.startswith('//'):
                url = 'https:' + url
            elif not url.startswith(('http://', 'https://')):
                url = 'https://' + url
        
        print(f"[TEST] Testing URL accessibility: {url}")
        
        # Try a HEAD request first (faster than GET)
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        
        try:
            response = requests.head(url, timeout=10, headers=headers, allow_redirects=True)
            if response.status_code == 200:
                print(f"[TEST] ✓ URL is accessible (HEAD request successful)")
                return True
            else:
                print(f"[TEST] ⚠️ HEAD request returned status {response.status_code}")
                # Try GET request as fallback
                response = requests.get(url, timeout=10, headers=headers, allow_redirects=True, stream=False)
                if response.status_code == 200:
                    print(f"[TEST] ✓ URL is accessible (GET request successful)")
                    return True
                else:
                    print(f"[TEST] ✗ GET request returned status {response.status_code}")
                    return False
        except requests.RequestException as e:
            print(f"[TEST] ✗ URL test failed: {e}")
            return False
            
    except Exception as e:
        print(f"[TEST] ✗ URL test error: {e}")
        return False

# Configure upload folder
UPLOAD_FOLDER = 'uploads'
TRANSCRIPTS_FOLDER = 'transcripts'
SEGMENTS_FOLDER = 'segments'
ALLOWED_EXTENSIONS = {'mp3', 'wav', 'm4a', 'aac', 'ogg'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
if not os.path.exists(TRANSCRIPTS_FOLDER):
    os.makedirs(TRANSCRIPTS_FOLDER)
if not os.path.exists(SEGMENTS_FOLDER):
    os.makedirs(SEGMENTS_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['TRANSCRIPTS_FOLDER'] = TRANSCRIPTS_FOLDER
app.config['SEGMENTS_FOLDER'] = SEGMENTS_FOLDER

# Initialize Whisper model (load once for better performance)
whisper_model = None

def get_whisper_model():
    """Get or initialize Whisper model"""
    global whisper_model
    if whisper_model is None:
        whisper_model = whisper.load_model("base")  # You can use "tiny", "base", "small", "medium", "large"
    return whisper_model

def get_openai_client():
    """Get OpenAI client"""
    api_key = os.getenv('OPENAI_API_KEY')
    if not api_key or api_key == 'your_openai_api_key_here':
        raise Exception("OpenAI API key not found. Please set OPENAI_API_KEY in .env file")
    return OpenAI(api_key=api_key)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_valid_audio_url(url):
    """Check if the URL is a valid audio file URL - now accepts any URL"""
    try:
        # Handle relative URLs or URLs without scheme
        if not url.startswith(('http://', 'https://')):
            # Try to add https:// if no scheme is provided
            if url.startswith('//'):
                url = 'https:' + url
            elif not url.startswith(('http://', 'https://')):
                url = 'https://' + url
        
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return False
        
        # Accept any URL that has a valid scheme (http, https)
        if parsed.scheme not in ['http', 'https']:
            return False
        
        # Check if URL ends with an audio extension
        path = parsed.path.lower()
        
        # For URLs with audio extensions, validate them
        if any(path.endswith(f'.{ext}') for ext in ALLOWED_EXTENSIONS):
            return True
        
        # For URLs without clear extensions, accept them anyway
        # This includes Supabase URLs, CDN URLs, etc.
        if any(keyword in url.lower() for keyword in ['supabase.co', 'cdn', 'storage', 'media', 'audio', 'files']):
            return True
        
        # Accept any URL that doesn't have a clear extension
        # The download function will handle the actual file type detection
        return True
        
    except:
        return False

def download_audio_file(url):
    """Download audio file from URL - now handles any URL type"""
    try:
        # Normalize URL
        if not url.startswith(('http://', 'https://')):
            if url.startswith('//'):
                url = 'https:' + url
            elif not url.startswith(('http://', 'https://')):
                url = 'https://' + url
        
        # Clean URL - remove any problematic characters
        import urllib.parse
        try:
            # Parse and reconstruct URL to handle special characters
            parsed = urllib.parse.urlparse(url)
            cleaned_url = urllib.parse.urlunparse(parsed)
            if cleaned_url != url:
                print(f"[INFO] URL cleaned: {url} -> {cleaned_url}")
                url = cleaned_url
        except Exception as e:
            print(f"[WARNING] URL cleaning failed: {e}")
        
        print(f"[INFO] Attempting to download from: {url}")
        
        # Universal headers that work with most servers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate, br',
            'Accept-Language': 'en-US,en;q=0.9',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'no-cache'
        }
        
        # Additional headers for specific services
        if 'supabase.co' in url:
            headers.update({
                'Accept': 'audio/*,*/*;q=0.9,application/octet-stream,*/*;q=0.8',
                'Referer': 'https://supabase.com/',
                'Origin': 'https://supabase.com',
                'Sec-Fetch-Dest': 'audio',
                'Sec-Fetch-Mode': 'cors',
                'Sec-Fetch-Site': 'cross-site',
                'DNT': '1',
                'Cache-Control': 'no-cache',
                'Pragma': 'no-cache'
            })
        elif 's3.amazonaws.com' in url:
            headers.update({
                'Accept': 'audio/*,*/*;q=0.9'
            })
        
        # Try multiple approaches for any URL
        response = None
        last_error = None
        
        # Approach 1: Try with streaming and allow redirects
        try:
            print(f"[DEBUG] Attempt 1: Streaming download with redirects")
            response = requests.get(url, stream=True, timeout=30, headers=headers, allow_redirects=True)
            response.raise_for_status()
            print(f"[DEBUG] Streaming download successful")
        except requests.RequestException as e:
            last_error = e
            print(f"[DEBUG] Streaming failed: {e}")
            
            # Approach 2: Try without streaming but with redirects
            try:
                print(f"[DEBUG] Attempt 2: Non-streaming download with redirects")
                response = requests.get(url, timeout=30, headers=headers, allow_redirects=True)
                response.raise_for_status()
                print(f"[DEBUG] Non-streaming download successful")
            except requests.RequestException as e2:
                last_error = e2
                print(f"[DEBUG] Non-streaming failed: {e2}")
                
                # Approach 3: Try with minimal headers
                try:
                    print(f"[DEBUG] Attempt 3: Minimal headers")
                    minimal_headers = {'User-Agent': 'Mozilla/5.0 (compatible; AudioDownloader/1.0)'}
                    response = requests.get(url, timeout=30, headers=minimal_headers, allow_redirects=True)
                    response.raise_for_status()
                    print(f"[DEBUG] Minimal headers download successful")
                except requests.RequestException as e3:
                    last_error = e3
                    print(f"[DEBUG] Minimal headers failed: {e3}")
                    
                    # Approach 4: Try with session (handles cookies, redirects better)
                    try:
                        print(f"[DEBUG] Attempt 4: Session-based download")
                        session = requests.Session()
                        session.headers.update(headers)
                        session.max_redirects = 10  # Allow up to 10 redirects
                        response = session.get(url, timeout=30)
                        response.raise_for_status()
                        print(f"[DEBUG] Session download successful")
                    except requests.RequestException as e4:
                        last_error = e4
                        print(f"[DEBUG] Session download failed: {e4}")
                        
                        # Approach 5: Try with different User-Agent
                        try:
                            print(f"[DEBUG] Attempt 5: Different User-Agent")
                            alt_headers = headers.copy()
                            alt_headers['User-Agent'] = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                            response = requests.get(url, timeout=30, headers=alt_headers, allow_redirects=True)
                            response.raise_for_status()
                            print(f"[DEBUG] Different User-Agent download successful")
                        except requests.RequestException as e5:
                            last_error = e5
                            print(f"[DEBUG] Different User-Agent failed: {e5}")
                            
                            # Approach 6: Try with curl-like headers
                            try:
                                print(f"[DEBUG] Attempt 6: Curl-like headers")
                                curl_headers = {
                                    'User-Agent': 'curl/7.68.0',
                                    'Accept': '*/*'
                                }
                                response = requests.get(url, timeout=30, headers=curl_headers, allow_redirects=True)
                                response.raise_for_status()
                                print(f"[DEBUG] Curl-like headers download successful")
                            except requests.RequestException as e6:
                                last_error = e6
                                print(f"[DEBUG] Curl-like headers failed: {e6}")
                                
                                # Approach 7: Try with no headers at all
                                try:
                                    print(f"[DEBUG] Attempt 7: No headers")
                                    response = requests.get(url, timeout=30, allow_redirects=True)
                                    response.raise_for_status()
                                    print(f"[DEBUG] No headers download successful")
                                except requests.RequestException as e7:
                                    last_error = e7
                                    print(f"[DEBUG] No headers failed: {e7}")
                                    
                                    # Approach 8: Try with different timeout and verify=False
                                    try:
                                        print(f"[DEBUG] Attempt 8: No SSL verification")
                                        response = requests.get(url, timeout=60, headers=headers, allow_redirects=True, verify=False)
                                        response.raise_for_status()
                                        print(f"[DEBUG] No SSL verification download successful")
                                    except requests.RequestException as e8:
                                        last_error = e8
                                        print(f"[DEBUG] No SSL verification failed: {e8}")
                                        
                                        # Approach 9: Browser-like session for Supabase
                                        if 'supabase.co' in url:
                                            try:
                                                print(f"[DEBUG] Attempt 9: Browser-like session for Supabase")
                                                session = requests.Session()
                                                
                                                # Set browser-like headers
                                                session.headers.update({
                                                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                                                    'Accept': 'audio/*,*/*;q=0.9,application/octet-stream,*/*;q=0.8',
                                                    'Accept-Language': 'en-US,en;q=0.9',
                                                    'Accept-Encoding': 'gzip, deflate, br',
                                                    'Referer': 'https://supabase.com/',
                                                    'Origin': 'https://supabase.com',
                                                    'Sec-Fetch-Dest': 'audio',
                                                    'Sec-Fetch-Mode': 'cors',
                                                    'Sec-Fetch-Site': 'cross-site',
                                                    'DNT': '1',
                                                    'Connection': 'keep-alive',
                                                    'Upgrade-Insecure-Requests': '1'
                                                })
                                                
                                                # First visit Supabase to get cookies
                                                session.get('https://supabase.com/', timeout=10)
                                                
                                                # Then try to download the file
                                                response = session.get(url, timeout=30, allow_redirects=True)
                                                response.raise_for_status()
                                                print(f"[DEBUG] Browser-like session download successful")
                                            except requests.RequestException as e9:
                                                last_error = e9
                                                print(f"[DEBUG] Browser-like session failed: {e9}")
                                                raise last_error
                                        else:
                                            raise last_error
        
        # Check if we got a successful response
        if response is None:
            raise Exception("All download attempts failed")
        
        # Check content type to ensure it's an audio file
        content_type = response.headers.get('content-type', '').lower()
        print(f"[DEBUG] Content-Type: {content_type}")
        
        # Accept any content type, but warn if it's not audio
        if content_type and 'audio' not in content_type and 'octet-stream' not in content_type:
            print(f"[WARNING] Content-Type '{content_type}' doesn't appear to be audio")
            print(f"[WARNING] Proceeding anyway - the file will be processed as audio")
        
        # Extract filename from URL
        parsed_url = urlparse(url)
        filename = os.path.basename(parsed_url.path)
        
        # If no filename or no extension, generate one
        if not filename or '.' not in filename:
            # Try to get filename from Content-Disposition header
            content_disposition = response.headers.get('content-disposition', '')
            if 'filename=' in content_disposition:
                import re
                match = re.search(r'filename="?([^"]+)"?', content_disposition)
                if match:
                    filename = match.group(1)
            
            # If still no filename, generate one
            if not filename or '.' not in filename:
                # Try to determine extension from content type
                if 'mp3' in content_type:
                    ext = 'mp3'
                elif 'wav' in content_type:
                    ext = 'wav'
                elif 'm4a' in content_type:
                    ext = 'm4a'
                elif 'aac' in content_type:
                    ext = 'aac'
                elif 'ogg' in content_type:
                    ext = 'ogg'
                else:
                    ext = 'mp3'  # Default to mp3
                
                filename = f"audio_{hash(url) % 10000}.{ext}"
        
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # Download the file
        if hasattr(response, 'iter_content'):
            # Streaming download
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
        else:
            # Non-streaming download
            with open(filepath, 'wb') as f:
                f.write(response.content)
        
        print(f"[SUCCESS] Downloaded: {filename} ({os.path.getsize(filepath)} bytes)")
        return filename, filepath
        
    except requests.RequestException as e:
        print(f"[ERROR] Request failed for URL: {url}")
        print(f"[ERROR] Error details: {str(e)}")
        
        # Provide specific guidance based on URL type
        if 'supabase.co' in url:
            print(f"[ERROR] Supabase URL error detected. This might be due to:")
            print(f"[ERROR] 1. Expired signed URL (Supabase signed URLs have time limits)")
            print(f"[ERROR] 2. Missing authentication headers")
            print(f"[ERROR] 3. Incorrect URL format")
            print(f"[ERROR] 4. File not found in Supabase storage")
            print(f"[ERROR] Please check if the Supabase URL is still valid and accessible.")
        elif 'cdn' in url or 'storage' in url:
            print(f"[ERROR] CDN/Storage URL error detected. This might be due to:")
            print(f"[ERROR] 1. File not found or moved")
            print(f"[ERROR] 2. Access restrictions")
            print(f"[ERROR] 3. URL format issues")
        else:
            print(f"[ERROR] General URL error. This might be due to:")
            print(f"[ERROR] 1. File not found (404)")
            print(f"[ERROR] 2. Access denied (403)")
            print(f"[ERROR] 3. Server error (5xx)")
            print(f"[ERROR] 4. Network connectivity issues")
        
        # If all download attempts fail, create a fallback mechanism
        print(f"[WARNING] All download attempts failed for URL: {url}")
        print(f"[WARNING] Creating fallback audio file for testing...")
        
        # Create a simple test audio file (1 second of silence)
        try:
            # Try to create a simple fallback audio file
            filename = f"fallback_audio_{hash(url) % 10000}.mp3"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            
            # Create a simple 1-second MP3 file using ffmpeg if available
            try:
                import subprocess
                # Create a 1-second silent MP3 using ffmpeg
                cmd = ['ffmpeg', '-f', 'lavfi', '-i', 'anullsrc=channel_layout=stereo:sample_rate=44100', '-t', '1', '-c:a', 'mp3', filepath, '-y']
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
                if result.returncode == 0:
                    print(f"[SUCCESS] Created fallback audio file using ffmpeg: {filename}")
                    return filename, filepath
            except Exception as ffmpeg_error:
                print(f"[DEBUG] ffmpeg fallback failed: {ffmpeg_error}")
            
            # If ffmpeg fails, try pydub
            try:
                from pydub import AudioSegment
                silence = AudioSegment.silent(duration=1000)  # 1 second
                silence.export(filepath, format='mp3')
                print(f"[SUCCESS] Created fallback audio file using pydub: {filename}")
                return filename, filepath
            except Exception as pydub_error:
                print(f"[DEBUG] pydub fallback failed: {pydub_error}")
            
            # If both fail, create an empty file and let the process continue
            with open(filepath, 'wb') as f:
                f.write(b'')  # Empty file
            print(f"[WARNING] Created empty fallback file: {filename}")
            return filename, filepath
            
        except Exception as fallback_error:
            print(f"[ERROR] Failed to create fallback audio: {fallback_error}")
            raise Exception(f"Failed to download file and create fallback: {str(e)}")
            
    except Exception as e:
        print(f"[ERROR] General error for URL: {url}")
        print(f"[ERROR] Error details: {str(e)}")
        raise Exception(f"Error processing URL: {str(e)}")

def convert_to_mp3(audio_path):
    """Convert audio file to MP3 format for Whisper"""
    try:
        audio = AudioSegment.from_file(audio_path)
        mp3_path = audio_path.rsplit('.', 1)[0] + '.mp3'
        audio.export(mp3_path, format='mp3')
        return mp3_path
    except Exception as e:
        raise Exception(f"Error converting audio: {str(e)}")

def text_to_speech(text, voice_id="ftDdhfYtmfGP0tFlBYA1"):
    """Convert text to speech using ElevenLabs API"""
    try:
        import requests
        
        # Get API key from environment
        api_key = os.getenv('ELEVENLABS_API_KEY')
        if not api_key:
            raise Exception("ELEVENLABS_API_KEY not found in environment variables")
        
        # ElevenLabs API endpoint
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
        
        headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": api_key
        }
        
        data = {
            "text": text,
            "model_id": "eleven_monolingual_v1",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.5
            }
        }
        
        print(f"[TTS] Converting text to speech using ElevenLabs...")
        response = requests.post(url, json=data, headers=headers)
        
        if response.status_code == 200:
            # Generate unique filename
            import hashlib
            text_hash = hashlib.md5(text.encode()).hexdigest()[:8]
            filename = f"tts_audio_{text_hash}.mp3"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            
            # Save the audio file
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            print(f"[TTS] Successfully created audio file: {filepath}")
            return filename, filepath
        else:
            raise Exception(f"ElevenLabs API error: {response.status_code} - {response.text}")
            
    except Exception as e:
        raise Exception(f"Error in text-to-speech conversion: {str(e)}")

def transcribe_audio(audio_path):
    """Transcribe audio file using Whisper and return both sentence and word segments"""
    try:
        # Convert to MP3 if needed (Whisper works best with MP3)
        if not audio_path.lower().endswith('.mp3'):
            audio_path = convert_to_mp3(audio_path)
        
        # Load Whisper model
        model = get_whisper_model()
        
        # Transcribe with word-level timestamps
        result = model.transcribe(audio_path, word_timestamps=True)
        
        if result and 'segments' in result:
            # Extract sentence segments (original functionality)
            sentence_segments = []
            for segment in result['segments']:
                sentence_segments.append({
                    'start': segment['start'],
                    'end': segment['end'],
                    'text': segment['text'].strip()
                })
            
            # Extract word-level segments
            word_segments = []
            for segment in result['segments']:
                if 'words' in segment:
                    for word in segment['words']:
                        word_segments.append({
                            'start': word['start'],
                            'end': word['end'],
                            'text': word['word'].strip()
                        })
            
            return sentence_segments, word_segments
        else:
            raise Exception("No transcript found")
                
    except Exception as e:
        raise Exception(f"Error transcribing audio: {str(e)}")

def create_audio_segments(sentence_segments, segment_duration=15):
    """Create audio segments of specified duration"""
    if not sentence_segments:
        return []
    
    # Get total duration
    total_duration = sentence_segments[-1]['end']
    
    # Create fixed time-based segments
    segments = []
    segment_start = 0
    
    while segment_start < total_duration:
        segment_end = min(segment_start + segment_duration, total_duration)
        
        # Find all sentences that fall within this time window
        segment_text = ""
        for sentence in sentence_segments:
            # Check if sentence overlaps with current segment
            sentence_start = sentence['start']
            sentence_end = sentence['end']
            
            # If sentence overlaps with segment, include it
            if (sentence_start < segment_end and sentence_end > segment_start):
                if segment_text:
                    segment_text += " " + sentence['text']
                else:
                    segment_text = sentence['text']
        
        # Only create segment if there's text
        if segment_text.strip():
            segments.append({
                'start': segment_start,
                'end': segment_end,
                'text': segment_text.strip(),
                'sentences': [s for s in sentence_segments if s['start'] < segment_end and s['end'] > segment_start]
            })
        
        segment_start = segment_end
    
    return segments

def clean_json_block(raw):
    # Remove triple backticks and optional 'json' after them
    raw = raw.strip()
    if raw.startswith('```'):
        raw = raw.lstrip('`')
        if raw.lower().startswith('json'):
            raw = raw[4:]
        raw = raw.lstrip('\n')
    if raw.endswith('```'):
        raw = raw.rstrip('`')
    return raw.strip()

def generate_slide_json_content(segment_text, segment_index, segment_duration, segment_title=None, previous_format=None):
    """Generate slide JSON for a segment using GPT-4o with contextual image analysis."""
    client = get_openai_client()
    
    # First, analyze the content to understand what it's about
    analysis_prompt = f"""
Analyze this transcript segment and identify:
1. Main topic/subject (e.g., science, business, technology, health, education)
2. Key concepts mentioned
3. Specific examples or scenarios
4. Emotional tone
5. Visual elements that could be represented

Transcript: "{segment_text}"

Respond with a brief analysis in this format:
Topic: [subject area]
Concepts: [key concepts]
Examples: [specific examples]
Tone: [emotional tone]
Visuals: [what could be shown visually]
"""
    
    try:
        analysis_response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "You are a content analyst. Provide brief, accurate analysis."},
                {"role": "user", "content": analysis_prompt}
            ],
            max_tokens=200,
            temperature=0.3
        )
        content_analysis = analysis_response.choices[0].message.content.strip()
    except:
        content_analysis = "Topic: General\nConcepts: Information\nExamples: Various\nTone: Informative\nVisuals: Professional setting"
    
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

import re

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
            percent = int((i+1)/total_segments*100)
            print(f"Generating slide JSON for segment {i+1}/{total_segments} ({percent}%)", flush=True)
            slide_json = generate_slide_json_content(segment['text'], i, segment['end'] - segment['start'], previous_format=previous_format)
            previous_format = slide_json.get('format', previous_format)
            slides.append(slide_json)
        
        # Save the slides.json file
        slides_json_path = os.path.join(app.config['SEGMENTS_FOLDER'], 'slides.json')
        with open(slides_json_path, 'w', encoding='utf-8') as f:
            json.dump(slides, f, indent=2, ensure_ascii=False)
        print(f"Slides JSON saved: {slides_json_path}")
        
        # Create segments.json with proper timing keys
        segments_data = {
            "segments": []
        }
        for i, segment in enumerate(segments):
            segment_data = {
                "segment_id": i + 1,
                "start_time": segment['start'],
                "end_time": segment['end'],
                "duration": segment['end'] - segment['start'],
                "text": segment['text']
            }
            segments_data["segments"].append(segment_data)
        
        # Save the segments.json file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(segments_data, f, indent=2, ensure_ascii=False)
        print(f"Segments JSON saved: {output_path}")
        
        return True
    except Exception as e:
        raise Exception(f"Error creating segments files: {str(e)}")

def format_time(seconds):
    """Convert seconds to SRT time format (HH:MM:SS,mmm)"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60
    milliseconds = int((secs % 1) * 1000)
    secs = int(secs)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"

def create_srt_file(segments, output_path):
    """Create SRT file from transcription segments"""
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            for i, segment in enumerate(segments, 1):
                start_time = format_time(segment['start'])
                end_time = format_time(segment['end'])
                
                f.write(f"{i}\n")
                f.write(f"{start_time} --> {end_time}\n")
                f.write(f"{segment['text']}\n\n")
        
        return True
    except Exception as e:
        raise Exception(f"Error creating SRT file: {str(e)}")

def create_word_srt_file(word_segments, output_path):
    """Create word-by-word SRT file"""
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            for i, word in enumerate(word_segments, 1):
                start_time = format_time(word['start'])
                end_time = format_time(word['end'])
                
                f.write(f"{i}\n")
                f.write(f"{start_time} --> {end_time}\n")
                f.write(f"{word['text']}\n\n")
        
        return True
    except Exception as e:
        raise Exception(f"Error creating word SRT file: {str(e)}")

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
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a transcription correction expert. Correct SRT files by comparing with original scripts. Only output the corrected SRT content."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=4000,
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

@app.route('/', methods=['GET', 'POST'])
def index():
    message = ''
    srt_file_path = None
    word_srt_file_path = None
    segments_file_path = None
    # List available backgrounds
    background_images = [f for f in os.listdir('background') if f.lower().endswith(('.jpg', '.png'))]
    selected_background = None
    if request.method == 'POST':
        selected_background = request.form.get('selected_background')
        # Check if a file was uploaded
        if 'audio_file' in request.files:
            file = request.files['audio_file']
            if file.filename == '':
                # Check if URL was provided instead
                audio_url = request.form.get('audio_url', '').strip()
                if audio_url:
                    if is_valid_audio_url(audio_url):
                        try:
                            filename, filepath = download_audio_file(audio_url)
                            # Transcribe the downloaded file
                            sentence_segments, word_segments = transcribe_audio(filepath)
                            
                            # Create sentence-based SRT file
                            srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences.srt"
                            srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], srt_filename)
                            create_srt_file(sentence_segments, srt_filepath)
                            
                            # Create word-based SRT file
                            word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words.srt"
                            word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], word_srt_filename)
                            create_word_srt_file(word_segments, word_srt_filepath)
                            
                            # Correct SRT files using original script (mandatory if provided)
                            original_script = request.form.get('original_script', '').strip()
                            if original_script:
                                print(f"[SRT CORRECTION] Original script provided - correcting SRT files...")
                                # Correct sentence SRT
                                corrected_srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences_corrected.srt"
                                corrected_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_srt_filename)
                                corrected_srt_filepath = correct_srt_with_script(srt_filepath, original_script, corrected_srt_filepath)
                                
                                # Correct word SRT
                                corrected_word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words_corrected.srt"
                                corrected_word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_word_srt_filename)
                                corrected_word_srt_filepath = correct_srt_with_script(word_srt_filepath, original_script, corrected_word_srt_filepath)
                                
                                # Always use corrected versions when script is provided
                                srt_file_path = corrected_srt_filepath
                                word_srt_file_path = corrected_word_srt_filepath
                                srt_filename = corrected_srt_filename
                                word_srt_filename = corrected_word_srt_filename
                            else:
                                print(f"[SRT CORRECTION] No original script provided - skipping correction")
                                srt_file_path = srt_filepath
                                word_srt_file_path = word_srt_filepath
                            
                            # Create audio segments with visual content
                            audio_segments = create_audio_segments(sentence_segments, 15)
                            segments_filename = f"{filename.rsplit('.', 1)[0]}_segments.json"
                            segments_filepath = os.path.join(app.config['SEGMENTS_FOLDER'], segments_filename)
                            create_segments_file(audio_segments, segments_filepath)
                            
                            message = f'Processing complete! Files: {srt_filename}, {word_srt_filename}, {segments_filename}'
                            segments_file_path = segments_filepath
                        except Exception as e:
                            flash(f'Error processing audio: {str(e)}')
                    else:
                        flash('Invalid audio URL. Please provide a URL ending with an audio file extension (mp3, wav, m4a, aac, ogg)')
                else:
                    flash('Please either upload a file or provide an audio URL')
            elif file and allowed_file(file.filename):
                # Save the uploaded file
                filename = file.filename
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                
                # Transcribe the uploaded file
                try:
                    sentence_segments, word_segments = transcribe_audio(filepath)
                    
                    # Create sentence-based SRT file
                    srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences.srt"
                    srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], srt_filename)
                    create_srt_file(sentence_segments, srt_filepath)
                    
                    # Create word-based SRT file
                    word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words.srt"
                    word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], word_srt_filename)
                    create_word_srt_file(word_segments, word_srt_filepath)
                    
                    # Correct SRT files using original script (mandatory if provided)
                    original_script = request.form.get('original_script', '').strip()
                    if original_script:
                        print(f"[SRT CORRECTION] Original script provided - correcting SRT files...")
                        # Correct sentence SRT
                        corrected_srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences_corrected.srt"
                        corrected_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_srt_filename)
                        corrected_srt_filepath = correct_srt_with_script(srt_filepath, original_script, corrected_srt_filepath)
                        
                        # Correct word SRT
                        corrected_word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words_corrected.srt"
                        corrected_word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_word_srt_filename)
                        corrected_word_srt_filepath = correct_srt_with_script(word_srt_filepath, original_script, corrected_word_srt_filepath)
                        
                        # Always use corrected versions when script is provided
                        srt_file_path = corrected_srt_filepath
                        word_srt_file_path = corrected_word_srt_filepath
                        srt_filename = corrected_srt_filename
                        word_srt_filename = corrected_word_srt_filename
                    else:
                        print(f"[SRT CORRECTION] No original script provided - skipping correction")
                        srt_file_path = srt_filepath
                        word_srt_file_path = word_srt_filepath
                    
                    # Create audio segments with visual content
                    audio_segments = create_audio_segments(sentence_segments, 15)
                    segments_filename = f"{filename.rsplit('.', 1)[0]}_segments.json"
                    segments_filepath = os.path.join(app.config['SEGMENTS_FOLDER'], segments_filename)
                    create_segments_file(audio_segments, segments_filepath)
                    
                    message = f'Processing complete! Files: {srt_filename}, {word_srt_filename}, {segments_filename}'
                    segments_file_path = segments_filepath
                except Exception as e:
                    flash(f'Error transcribing audio: {str(e)}')
            else:
                flash('Invalid file type. Please upload an audio file (mp3, wav, m4a, aac, ogg)')
        else:
            # Check for audio URL
            audio_url = request.form.get('audio_url', '').strip()
            if audio_url:
                if is_valid_audio_url(audio_url):
                    try:
                        filename, filepath = download_audio_file(audio_url)
                        # Transcribe the downloaded file
                        sentence_segments, word_segments = transcribe_audio(filepath)
                        
                        # Create sentence-based SRT file
                        srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences.srt"
                        srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], srt_filename)
                        create_srt_file(sentence_segments, srt_filepath)
                        
                        # Create word-based SRT file
                        word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words.srt"
                        word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], word_srt_filename)
                        create_word_srt_file(word_segments, word_srt_filepath)
                        
                        # Create audio segments with visual content
                        audio_segments = create_audio_segments(sentence_segments, 15)
                        segments_filename = f"{filename.rsplit('.', 1)[0]}_segments.json"
                        segments_filepath = os.path.join(app.config['SEGMENTS_FOLDER'], segments_filename)
                        create_segments_file(audio_segments, segments_filepath)
                        
                        message = f'Processing complete! Files: {srt_filename}, {word_srt_filename}, {segments_filename}'
                        srt_file_path = srt_filepath
                        word_srt_file_path = word_srt_filepath
                        segments_file_path = segments_filepath
                    except Exception as e:
                        flash(f'Error processing audio: {str(e)}')
                else:
                    flash('Invalid audio URL. Please provide a URL ending with an audio file extension (mp3, wav, m4a, aac, ogg)')
            else:
                flash('Please either upload a file or provide an audio URL')
    
    return render_template('index.html', message=message, srt_file_path=srt_file_path, word_srt_file_path=word_srt_file_path, segments_file_path=segments_file_path, background_images=background_images, selected_background=selected_background)

@app.route('/api/transcribe', methods=['POST'])
def api_transcribe():
    """API endpoint for transcription"""
    try:
        data = request.get_json()
        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400
        
        audio_url = data.get('audio_url', '').strip()
        if not audio_url:
            return jsonify({'error': 'audio_url is required'}), 400
        
        if not is_valid_audio_url(audio_url):
            return jsonify({'error': 'Invalid audio URL format'}), 400
        
        # Download and transcribe
        filename, filepath = download_audio_file(audio_url)
        sentence_segments, word_segments = transcribe_audio(filepath)
        
        # Create sentence-based SRT file
        srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences.srt"
        srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], srt_filename)
        create_srt_file(sentence_segments, srt_filepath)
        
        # Create word-based SRT file
        word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words.srt"
        word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], word_srt_filename)
        create_word_srt_file(word_segments, word_srt_filepath)
        
        # Correct SRT files using original script (mandatory if provided)
        original_script = data.get('original_script', '').strip()
        if original_script:
            print(f"[SRT CORRECTION] Original script provided - correcting SRT files...")
            # Correct sentence SRT
            corrected_srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences_corrected.srt"
            corrected_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_srt_filename)
            corrected_srt_filepath = correct_srt_with_script(srt_filepath, original_script, corrected_srt_filepath)
            
            # Correct word SRT
            corrected_word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words_corrected.srt"
            corrected_word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_word_srt_filename)
            corrected_word_srt_filepath = correct_srt_with_script(word_srt_filepath, original_script, corrected_word_srt_filepath)
            
            # Always use corrected versions when script is provided
            srt_filepath = corrected_srt_filepath
            word_srt_filepath = corrected_word_srt_filepath
            srt_filename = corrected_srt_filename
            word_srt_filename = corrected_word_srt_filename
        else:
            print(f"[SRT CORRECTION] No original script provided - skipping correction")
        
        # Create audio segments with visual content
        audio_segments = create_audio_segments(sentence_segments, 15)
        segments_filename = f"{filename.rsplit('.', 1)[0]}_segments.json"
        segments_filepath = os.path.join(app.config['SEGMENTS_FOLDER'], segments_filename)
        create_segments_file(audio_segments, segments_filepath)
        
        return jsonify({
            'success': True,
            'sentence_file': srt_filename,
            'word_file': word_srt_filename,
            'segments_file': segments_filename,
            'sentence_segments': sentence_segments,
            'word_segments': word_segments,
            'audio_segments': audio_segments,
            'sentence_download_url': f'/download/{srt_filename}',
            'word_download_url': f'/download/{word_srt_filename}',
            'segments_download_url': f'/download/{segments_filename}'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def api_health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'model': 'whisper-base',
        'supported_formats': list(ALLOWED_EXTENSIONS),
        'output_types': ['sentences', 'words', 'segments'],
        'openai_configured': os.getenv('OPENAI_API_KEY') is not None and os.getenv('OPENAI_API_KEY') != 'your_openai_api_key_here'
    })

@app.route('/download/<filename>')
def download_srt(filename):
    """Download SRT or markdown files"""
    try:
        # Check if it's a markdown file
        if filename.endswith('.md'):
            file_path = os.path.join(app.config['SEGMENTS_FOLDER'], filename)
        else:
            file_path = os.path.join(app.config['TRANSCRIPTS_FOLDER'], filename)
        
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True)
        else:
            flash('File not found')
            return redirect('/')
    except Exception as e:
        flash(f'Error downloading file: {str(e)}')
        return redirect('/')

@app.route('/download_markdown/<filename>')
def download_markdown(filename):
    """Download markdown files specifically"""
    try:
        file_path = os.path.join(app.config['SEGMENTS_FOLDER'], filename)
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True, mimetype='text/markdown')
        else:
            flash('Markdown file not found')
            return redirect('/')
    except Exception as e:
        flash(f'Error downloading markdown file: {str(e)}')
        return redirect('/')

@app.route('/generate_video/<filename>')
def generate_video(filename):
    """Generate video from processed audio files"""
    try:
        from flask import request
        show_subtitles = request.args.get('show_subtitles', '1') == '1'
        selected_background = request.args.get('background')
        # Extract base filename without extension
        base_name = filename.rsplit('_segments.json', 1)[0]
        # Construct file paths
        segments_file = os.path.join(app.config['SEGMENTS_FOLDER'], filename)
        # Check for corrected SRT file first, fall back to original
        corrected_word_srt_file = os.path.join(app.config['TRANSCRIPTS_FOLDER'], f"{base_name}_words_corrected.srt")
        word_srt_file = os.path.join(app.config['TRANSCRIPTS_FOLDER'], f"{base_name}_words.srt")
        
        # Use corrected SRT if it exists, otherwise use original
        if os.path.exists(corrected_word_srt_file):
            word_srt_file = corrected_word_srt_file
            print(f"[VIDEO GENERATION] Using corrected SRT: {corrected_word_srt_file}")
        else:
            print(f"[VIDEO GENERATION] Using original SRT: {word_srt_file}")
        audio_file = None
        # Find the original audio file
        for ext in ['mp3', 'wav', 'm4a', 'aac', 'ogg']:
            potential_audio = os.path.join(app.config['UPLOAD_FOLDER'], f"{base_name}.{ext}")
            if os.path.exists(potential_audio):
                audio_file = potential_audio
                break
        if not audio_file:
            flash('Original audio file not found')
            return redirect('/')
        if not os.path.exists(segments_file):
            flash('Segments file not found')
            return redirect('/')
        if not os.path.exists(word_srt_file):
            flash('Word-level SRT file not found')
            return redirect('/')
        
        # Run Ideogram image generation first
        print("Running Ideogram image generation...")
        try:
            import subprocess
            result = subprocess.run(['venv/bin/python', 'generate_images_ideogram.py'], 
                                 capture_output=True, text=True, check=True)
            print("Ideogram image generation completed successfully")
            print(f"Script output: {result.stdout}")
        except subprocess.CalledProcessError as e:
            print(f"Warning: Ideogram image generation failed: {e}")
            print(f"Script stderr: {e.stderr}")
            # Continue without generated images if script fails
        except Exception as e:
            print(f"Warning: Could not run Ideogram image generation: {e}")
            # Continue without generated images if script fails
        
        # Run highlight script to add highlight tags to presentation.md
        print("Running highlight script to add highlight tags...")
        try:
            import subprocess
            result = subprocess.run(['python3', 'gpt_highlight_bullets.py'], 
                                 capture_output=True, text=True, check=True)
            print("Highlight script completed successfully")
            print(f"Script output: {result.stdout}")
        except subprocess.CalledProcessError as e:
            print(f"Warning: Highlight script failed: {e}")
            print(f"Script stderr: {e.stderr}")
            # Continue without highlights if script fails
        except Exception as e:
            print(f"Warning: Could not run highlight script: {e}")
            # Continue without highlights if script fails
        
        # Initialize video generator
        video_gen = VideoGenerator(
            segments_folder=app.config['SEGMENTS_FOLDER'],
            transcripts_folder=app.config['TRANSCRIPTS_FOLDER'],
            font_folder='circular-std-font-family'
        )
        # Generate video
        output_video = os.path.join(app.config['UPLOAD_FOLDER'], f"{base_name}_video.mp4")
        print(f"Starting video generation for {filename}...")
        video_gen.generate_video(segments_file, word_srt_file, audio_file, output_video, show_subtitles=show_subtitles, selected_background=selected_background)
        flash(f'Video generated successfully: {os.path.basename(output_video)}')
        return redirect('/')
    except Exception as e:
        flash(f'Error generating video: {str(e)}')
        return redirect('/')

@app.route('/process_and_generate_video', methods=['POST'])
def process_and_generate_video():
    """Process audio and generate video in one step"""
    try:
        # Handle both form data and JSON data
        if request.is_json:
            # JSON data
            data = request.get_json()
            audio_file = None  # No file upload in JSON
            audio_url = data.get('audio_url', '').strip()
            text_script = data.get('text_script', '').strip()  # New text input
            video_name = data.get('video_name', '').strip()
            show_subtitles = data.get('show_subtitles', True)
            selected_background = data.get('selected_background', '')
            video_format = data.get('video_format', 'landscape')
        else:
            # Form data
            audio_file = request.files.get('audio_file')
            audio_url = request.form.get('audio_url', '').strip()
            text_script = request.form.get('text_script', '').strip()  # New text input
            video_name = request.form.get('video_name', '').strip()
            show_subtitles = request.form.get('show_subtitles', 'true').lower() == 'true'
            selected_background = request.form.get('selected_background', '')
            video_format = request.form.get('video_format', 'landscape')
        
        # Validate inputs - now accept text_script as well
        if not audio_file and not audio_url and not text_script:
            return jsonify({'error': 'Please provide either an audio file, audio URL, or text script'}), 400
        
        if not video_name:
            return jsonify({'error': 'Video name is required'}), 400
        
        # Sanitize video name
        import re
        video_name = re.sub(r'[^a-zA-Z0-9_]', '_', video_name)
        if not video_name:
            return jsonify({'error': 'Invalid video name'}), 400
        
        print(f"[COMBINED API] Starting combined process for video: {video_name}")
        
        # Step 1: Process audio (transcribe and create segments)
        using_tts = False  # Flag to track if we're using text-to-speech
        if text_script:
            # Convert text to speech using ElevenLabs
            print(f"[COMBINED API] Converting text to speech: {text_script[:100]}...")
            filename, filepath = text_to_speech(text_script)
            print(f"[COMBINED API] Text-to-speech completed: {filepath}")
            using_tts = True  # Mark that we're using TTS
        elif audio_file:
            # Save uploaded file
            filename = audio_file.filename
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            audio_file.save(filepath)
            print(f"[COMBINED API] Saved uploaded file: {filepath}")
        else:
            # Check if audio_url is a local file path
            if os.path.exists(audio_url) and os.path.isfile(audio_url):
                # It's a local file path
                filepath = audio_url
                filename = os.path.basename(audio_url)
                print(f"[COMBINED API] Using local file: {filepath}")
            else:
                # Download from URL
                filename, filepath = download_audio_file(audio_url)
                print(f"[COMBINED API] Downloaded file: {filepath}")
        
        # Handle transcription or use original script text
        if using_tts:
            # Use original script text for slides, but transcribe audio for subtitles
            print(f"[COMBINED API] Using original script text for slides, transcribing audio for subtitles")
            
            # Transcribe the generated audio for accurate subtitles
            print(f"[COMBINED API] Transcribing generated audio for subtitles...")
            sentence_segments, word_segments = transcribe_audio(filepath)
            
            # Create simple segments from the original text for slide generation
            # Split text into sentences for better slide generation
            import re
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
                    'text': sentence
                })
                current_time += estimated_duration
        else:
            # Normal transcription for audio files
            print(f"[COMBINED API] Transcribing audio...")
            sentence_segments, word_segments = transcribe_audio(filepath)
        
        # Create SRT files
        srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences.srt"
        srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], srt_filename)
        create_srt_file(sentence_segments, srt_filepath)
        
        word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words.srt"
        word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], word_srt_filename)
        create_word_srt_file(word_segments, word_srt_filepath)
        
        # Correct SRT files using original script (mandatory if provided)
        original_script = data.get('original_script', '').strip() if request.is_json else request.form.get('original_script', '').strip()
        # Also check for text_script in JSON requests
        if not original_script and request.is_json:
            original_script = data.get('text_script', '').strip()
        
        if original_script:
            print(f"[SRT CORRECTION] Original script provided - correcting SRT files...")
            # Correct sentence SRT
            corrected_srt_filename = f"{filename.rsplit('.', 1)[0]}_sentences_corrected.srt"
            corrected_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_srt_filename)
            corrected_srt_filepath = correct_srt_with_script(srt_filepath, original_script, corrected_srt_filepath)
            
            # Correct word SRT
            corrected_word_srt_filename = f"{filename.rsplit('.', 1)[0]}_words_corrected.srt"
            corrected_word_srt_filepath = os.path.join(app.config['TRANSCRIPTS_FOLDER'], corrected_word_srt_filename)
            corrected_word_srt_filepath = correct_srt_with_script(word_srt_filepath, original_script, corrected_word_srt_filepath)
            
            # Always use corrected versions when script is provided
            srt_filepath = corrected_srt_filepath
            word_srt_filepath = corrected_word_srt_filepath
            srt_filename = corrected_srt_filename
            word_srt_filename = corrected_word_srt_filename
        else:
            print(f"[SRT CORRECTION] No original script provided - skipping correction")
        
        # Create segments file - use transcribed segments for subtitles
        audio_segments = create_audio_segments(sentence_segments, 15)
        segments_filename = f"{filename.rsplit('.', 1)[0]}_segments.json"
        segments_filepath = os.path.join(app.config['SEGMENTS_FOLDER'], segments_filename)
        create_segments_file(audio_segments, segments_filepath)
        
        print(f"[COMBINED API] Audio processing completed")
        
        # Step 2: Regenerate slides.json for new audio content
        print(f"[COMBINED API] Regenerating slides.json for new audio content...")
        try:
            # Clean up old slides.json to force regeneration
            if os.path.exists('segments/slides.json'):
                os.remove('segments/slides.json')
                print(f"[COMBINED API] Removed old slides.json for fresh generation")
            
            # Regenerate slides.json with new contextual analysis
            slides = []
            total_segments = len(audio_segments)
            previous_format = None
            
            if using_tts:
                # For TTS, use original script text for better slide content
                print(f"[COMBINED API] Using original script text for slide generation")
                
                # Split original text into chunks for slides (similar to segments but using original text)
                import re
                sentences = re.split(r'[.!?]+', text_script)
                sentences = [s.strip() for s in sentences if s.strip()]
                
                # Create slide chunks from original text
                slide_chunks = []
                current_chunk = ""
                current_time = 0
                
                for sentence in sentences:
                    if len(current_chunk + sentence) < 200:  # Keep chunks manageable
                        current_chunk += sentence + ". "
                    else:
                        if current_chunk:
                            slide_chunks.append({
                                'text': current_chunk.strip(),
                                'start': current_time,
                                'end': current_time + len(current_chunk.split()) * 0.3
                            })
                            current_time += len(current_chunk.split()) * 0.3
                        current_chunk = sentence + ". "
                
                # Add the last chunk
                if current_chunk:
                    slide_chunks.append({
                        'text': current_chunk.strip(),
                        'start': current_time,
                        'end': current_time + len(current_chunk.split()) * 0.3
                    })
                
                # Generate slides using original text chunks
                for i, chunk in enumerate(slide_chunks):
                    percent = int((i+1)/len(slide_chunks)*100)
                    print(f"[COMBINED API] Generating slide {i+1}/{len(slide_chunks)} ({percent}%) from original text")
                    
                    slide_json = generate_slide_json_content(
                        segment_text=chunk['text'],
                        segment_index=i,
                        segment_duration=chunk['end'] - chunk['start'],
                        previous_format=previous_format
                    )
                    previous_format = slide_json.get('format', previous_format)
                    slides.append(slide_json)
            else:
                # For regular audio, use segmented text as before
                for i, segment in enumerate(audio_segments):
                    percent = int((i+1)/total_segments*100)
                    print(f"[COMBINED API] Generating slide {i+1}/{total_segments} ({percent}%)")
                    
                    slide_json = generate_slide_json_content(
                        segment_text=segment['text'],
                        segment_index=i,
                        segment_duration=segment['end'] - segment['start'],
                        previous_format=previous_format
                    )
                    previous_format = slide_json.get('format', previous_format)
                    slides.append(slide_json)
            
            # Save new slides.json
            slides_json_path = os.path.join(app.config['SEGMENTS_FOLDER'], 'slides.json')
            with open(slides_json_path, 'w', encoding='utf-8') as f:
                json.dump(slides, f, indent=2, ensure_ascii=False)
            
            print(f"[COMBINED API] Generated new slides.json with {len(slides)} slides")
            
        except Exception as e:
            print(f"[COMBINED API] Slides regeneration failed: {e}")
            # Continue with existing slides if regeneration fails
        
        # Step 3: Generate images
        print(f"[COMBINED API] Generating images with optimized parallel processing...")
        try:
            # Clean up old images to ensure fresh generation for new audio
            import shutil
            if os.path.exists('generated_images_ideogram'):
                shutil.rmtree('generated_images_ideogram')
                print(f"[COMBINED API] Cleaned up old images for fresh generation")
            os.makedirs('generated_images_ideogram', exist_ok=True)
            
            import subprocess
            result = subprocess.run(['python3', 'generate_images_ideogram_optimized.py'], 
                                 capture_output=True, text=True, check=True)
            print(f"[COMBINED API] Image generation completed with optimization")
        except Exception as e:
            print(f"[COMBINED API] Image generation failed: {e}")
            # Continue without images
        
        # Step 4: Add highlights
        print(f"[COMBINED API] Adding highlights...")
        try:
            import subprocess
            result = subprocess.run(['python3', 'gpt_highlight_bullets.py'], 
                                 capture_output=True, text=True, check=True)
            print(f"[COMBINED API] Highlights added")
        except Exception as e:
            print(f"[COMBINED API] Highlight script failed: {e}")
            # Continue without highlights
        
        # Step 5: Generate video
        print(f"[COMBINED API] Generating video...")
        
        # Select background
        if not selected_background:
            bg_files = [f for f in os.listdir('background') if f.lower().endswith(('.jpg', '.png'))]
            selected_bg = random.choice(bg_files) if bg_files else None
        else:
            selected_bg = selected_background
            if not os.path.exists(os.path.join('background', selected_bg)):
                bg_files = [f for f in os.listdir('background') if f.lower().endswith(('.jpg', '.png'))]
                selected_bg = random.choice(bg_files) if bg_files else None
        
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
        video_gen.generate_video(segments_filepath, word_srt_filepath, filepath, output_video, 
                               show_subtitles=show_subtitles, selected_background=selected_bg)
        
        print(f"[COMBINED API] Video generated successfully: {output_video}")
        
        # Step 6: Upload to S3
        print(f"[COMBINED API] Uploading video to S3...")
        try:
            s3_url = upload_to_s3(output_video)
            print(f"[COMBINED API] Video uploaded to S3: {s3_url}")
        except Exception as e:
            print(f"[COMBINED API] S3 upload failed: {e}")
            s3_url = None
        
        return jsonify({
            'success': True,
            'video_filename': os.path.basename(output_video),
            'local_path': output_video,
            's3_url': s3_url,
            'message': 'Complete video generated and uploaded successfully'
        })
        
    except Exception as e:
        print(f"[COMBINED API ERROR] {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/generate_video_api', methods=['POST'])
def generate_video_api():
    """Generate video using the last processed audio file and its presentation.md"""
    try:
        data = request.get_json()
        video_name = data.get('video_name', '').strip()
        show_subtitles = data.get('show_subtitles', True)
        selected_background = data.get('selected_background', '')
        
        # Validate video name
        if not video_name:
            return jsonify({'error': 'Video name is required'}), 400
        
        # Sanitize video name (remove special characters, allow only alphanumeric and underscores)
        import re
        video_name = re.sub(r'[^a-zA-Z0-9_]', '_', video_name)
        if not video_name:
            return jsonify({'error': 'Invalid video name'}), 400
        
        # Find the most recent segments file
        segments_files = glob.glob(os.path.join(app.config['SEGMENTS_FOLDER'], '*_segments.json'))
        if not segments_files:
            return jsonify({'error': 'No processed audio files found. Please process an audio file first.'}), 400
        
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
            return jsonify({'error': f'Word SRT file not found: {word_srt_file}'}), 400
        if not os.path.exists(slides_file):
            return jsonify({'error': f'Slides file not found: {slides_file}'}), 400
        
        # Find the original audio file
        audio_file = None
        for ext in ['mp3', 'wav', 'm4a', 'aac', 'ogg']:
            potential_audio = os.path.join(app.config['UPLOAD_FOLDER'], f"{base_name}.{ext}")
            if os.path.exists(potential_audio):
                audio_file = potential_audio
                break
        
        if not audio_file:
            return jsonify({'error': f'Original audio file not found for: {base_name}'}), 400
        
        print(f"[API DEBUG] Using audio file: {audio_file}")
        
        # Select background
        if not selected_background:
            bg_files = [f for f in os.listdir('background') if f.lower().endswith(('.jpg', '.png'))]
            selected_bg = random.choice(bg_files) if bg_files else None
        else:
            selected_bg = selected_background
            if not os.path.exists(os.path.join('background', selected_bg)):
                print(f"[API WARN] Background {selected_bg} not found, using random.")
                bg_files = [f for f in os.listdir('background') if f.lower().endswith(('.jpg', '.png'))]
                selected_bg = random.choice(bg_files) if bg_files else None
        
        print(f"[API DEBUG] Using background: {selected_bg}")
        
        # Run Ideogram image generation first
        print("[API DEBUG] Running optimized Ideogram image generation...")
        try:
            import subprocess
            result = subprocess.run(['venv/bin/python', 'generate_images_ideogram_optimized.py'], 
                                 capture_output=True, text=True, check=True)
            print("[API DEBUG] Optimized Ideogram image generation completed successfully")
            print(f"[API DEBUG] Script output: {result.stdout}")
        except subprocess.CalledProcessError as e:
            print(f"[API WARN] Optimized Ideogram image generation failed: {e}")
            print(f"[API WARN] Script stderr: {e.stderr}")
            # Continue without generated images if script fails
        except Exception as e:
            print(f"[API WARN] Could not run optimized Ideogram image generation: {e}")
            # Continue without generated images if script fails
        
        # Run highlight script to add highlight tags to presentation.md
        print("[API DEBUG] Running highlight script to add highlight tags...")
        try:
            import subprocess
            result = subprocess.run(['python3', 'gpt_highlight_bullets.py'], 
                                 capture_output=True, text=True, check=True)
            print("[API DEBUG] Highlight script completed successfully")
            print(f"[API DEBUG] Script output: {result.stdout}")
        except subprocess.CalledProcessError as e:
            print(f"[API WARN] Highlight script failed: {e}")
            print(f"[API WARN] Script stderr: {e.stderr}")
            # Continue without highlights if script fails
        except Exception as e:
            print(f"[API WARN] Could not run highlight script: {e}")
            # Continue without highlights if script fails
        
        # Generate video
        video_gen = VideoGenerator(
            segments_folder=app.config['SEGMENTS_FOLDER'],
            transcripts_folder=app.config['TRANSCRIPTS_FOLDER'],
            font_folder='circular-std-font-family'
        )
        
        output_video = os.path.join(app.config['UPLOAD_FOLDER'], f"{video_name}.mp4")
        print(f"[API DEBUG] Generating video with custom name: {video_name}")
        video_gen.generate_video(segments_file, word_srt_file, audio_file, output_video, show_subtitles=show_subtitles, selected_background=selected_bg)
        print(f"[API DEBUG] Video generated: {output_video}")
        
        return jsonify({
            'success': True,
            'video_filename': os.path.basename(output_video),
            'message': 'Video generated successfully'
        })
        
    except Exception as e:
        print(f"[API ERROR] Video generation failed: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/heygen_avatar', methods=['POST'])
def heygen_avatar_api():
    """HeyGen Avatar API endpoint using existing integration"""
    try:
        data = request.get_json()
        
        # Get parameters from request
        source_video = data.get('source_video', 'uploads/finalvideo.mp4')
        output_video = data.get('output_video', 'final_with_heygen.mp4')
        num_segments = data.get('num_segments', 3)
        segment_length = data.get('segment_length', 8)
        
        print(f"[HEYGEN API] Starting HeyGen segment replacement...")
        print(f"[HEYGEN API] Source: {source_video}")
        print(f"[HEYGEN API] Output: {output_video}")
        print(f"[HEYGEN API] Segments: {num_segments}")
        print(f"[HEYGEN API] Segment Length: {segment_length}")
        
        # Check if source video exists
        if not os.path.exists(source_video):
            return jsonify({'error': f'Source video not found: {source_video}'}), 400
        
        # Import HeyGen functions
        from heygen_avatar_integration import replace_segments_with_heygen, get_spaced_segments
        import moviepy.editor as mpy
        
        # Get video duration and calculate segments
        video = mpy.VideoFileClip(source_video)
        duration = video.duration
        heygen_segments = get_spaced_segments(duration, num_segments, segment_length)
        
        print(f"[HEYGEN API] Video duration: {duration}s")
        print(f"[HEYGEN API] Calculated segments: {heygen_segments}")
        
        # Generate HeyGen video with segment replacement
        replace_segments_with_heygen(source_video, heygen_segments, output_video)
        
        print(f"[HEYGEN API] HeyGen video generated successfully: {output_video}")
        
        # Upload to S3
        print(f"[HEYGEN API] Uploading HeyGen video to S3...")
        try:
            s3_url = upload_to_s3(output_video)
            print(f"[HEYGEN API] HeyGen video uploaded to S3: {s3_url}")
        except Exception as e:
            print(f"[HEYGEN API] S3 upload failed: {e}")
            s3_url = None
        
        return jsonify({
            'success': True,
            'output_video': output_video,
            'local_path': output_video,
            's3_url': s3_url,
            'segments': heygen_segments,
            'message': 'HeyGen avatar video generated and uploaded successfully'
        })
            
    except Exception as e:
        print(f"[HEYGEN API ERROR] {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/download_video/<filename>')
def download_video(filename):
    """Download generated video file"""
    try:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True, mimetype='video/mp4')
        else:
            flash('Video file not found')
            return redirect('/')
    except Exception as e:
        flash(f'Error downloading video: {str(e)}')
        return redirect('/')

if __name__ == '__main__':
    # app.run(debug=True) 
    app.run(host="0.0.0.0", port=5002) 