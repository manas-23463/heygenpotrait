# Text-to-Speech Integration

## 🎤 New Feature: Text Script Input

The `/process_and_generate_video` API endpoint now supports **text script input** in addition to audio files and URLs.

## 📝 How It Works

1. **Text Input**: Send a `text_script` parameter with your text
2. **TTS Conversion**: The text is converted to speech using ElevenLabs API
3. **Hybrid Approach**: Original script text for slides, transcribed audio for subtitles
4. **Video Generation**: The generated audio is processed through the normal pipeline

## 🔧 API Usage

### JSON Request Format
```json
{
    "text_script": "Your text content here. This will be converted to speech and used to generate the video.",
    "video_name": "my_video",
    "show_subtitles": true,
    "selected_background": "",
    "video_format": "landscape"
}
```

### Form Data Format
```
text_script=Your text content here
video_name=my_video
show_subtitles=true
selected_background=
video_format=landscape
```

## 🎯 Benefits

- **Perfect Slides**: Uses the exact original text for 100% accurate slide content
- **Accurate Subtitles**: Uses transcribed audio for perfect subtitle timing
- **Best of Both Worlds**: Combines original text quality with audio timing accuracy
- **Consistent Voice**: Uses ElevenLabs for high-quality, consistent voice
- **Easy Integration**: Works with existing API structure

## 🔑 Requirements

- ElevenLabs API key in `.env` file: `ELEVENLABS_API_KEY=your_key_here`
- Voice ID: `ftDdhfYtmfGP0tFlBYA1`

## 🧪 Testing

Run the test script to verify functionality:
```bash
python3 test_hybrid_approach.py
```

## 📋 Input Priority

The API accepts inputs in this priority order:
1. `text_script` - Convert text to speech (hybrid approach: original text for slides, transcribed audio for subtitles)
2. `audio_file` - Uploaded audio file (transcribed with Whisper)
3. `audio_url` - Audio file URL (transcribed with Whisper)

Only one input type is required.

## ⚡ Performance

When using `text_script`:
- ✅ Original text for perfect slide content
- ✅ Transcribed audio for accurate subtitle timing
- ✅ ElevenLabs audio quality
- ✅ Best of both approaches

## 🔄 Process Flow

### For Text-to-Speech (Hybrid Approach):
1. **Input**: User provides `text_script`
2. **TTS**: Convert text to speech using ElevenLabs
3. **Transcription**: Transcribe generated audio for subtitle timing
4. **Slides**: Use original text directly for slide generation
5. **Subtitles**: Use transcribed audio for accurate timing
6. **Video**: Generate video with perfect content and timing

### For Audio Files/URLs:
1. **Input**: User provides audio file or URL
2. **Transcription**: Use Whisper to transcribe audio
3. **Slides**: Use transcribed text for slide generation
4. **Subtitles**: Use transcribed text for subtitle generation
5. **Video**: Generate video with transcribed content

## 🎯 Why This Approach?

- **Slides**: Original text ensures perfect content quality and intent
- **Subtitles**: Transcribed audio ensures perfect timing synchronization
- **Accuracy**: Eliminates transcription errors in slide content
- **Timing**: Maintains perfect subtitle-audio synchronization 