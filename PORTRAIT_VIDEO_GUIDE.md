# Portrait Video Generation Guide

## 📱 Portrait Video Generation

Generate vertical/portrait videos optimized for mobile platforms like Instagram, TikTok, YouTube Shorts, and more.

## 🎯 Request Body Examples

### Basic Portrait Video
```json
{
  "text_script": "Welcome to our comprehensive guide on digital marketing strategies. In today's competitive landscape, understanding your target audience is crucial for success. We'll explore key concepts including social media marketing, content creation, and data analytics. Let's dive into the fundamentals of building a strong online presence and driving meaningful engagement with your customers.",
  "video_name": "digital_marketing_portrait",
  "show_subtitles": true,
  "selected_background": "",
  "video_format": "portrait"
}
```

### Social Media Content
```json
{
  "text_script": "5 Quick Tips for Better Productivity: First, start your day with a clear plan. Second, eliminate distractions by putting your phone away. Third, use the Pomodoro technique for focused work sessions. Fourth, take regular breaks to maintain energy. Fifth, review and adjust your methods regularly.",
  "video_name": "productivity_tips",
  "show_subtitles": true,
  "selected_background": "",
  "video_format": "portrait"
}
```

### Educational Content
```json
{
  "text_script": "Today we're learning about photosynthesis. Plants use sunlight, water, and carbon dioxide to create their own food. This process happens in the chloroplasts, which contain a green pigment called chlorophyll. The oxygen we breathe is actually a byproduct of this amazing process.",
  "video_name": "photosynthesis_lesson",
  "show_subtitles": true,
  "selected_background": "",
  "video_format": "portrait"
}
```

### Business Presentation
```json
{
  "text_script": "Our quarterly results show strong growth across all departments. Revenue increased by 25% compared to last quarter, with our new product line contributing significantly to this success. Customer satisfaction scores are at an all-time high, and we've expanded our team to support future growth initiatives.",
  "video_name": "quarterly_report",
  "show_subtitles": true,
  "selected_background": "",
  "video_format": "portrait"
}
```

## 🔧 API Endpoint

**URL:** `http://localhost:5002/process_and_generate_video`
**Method:** `POST`
**Content-Type:** `application/json`

## 📋 Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `text_script` | string | Yes* | Text content to convert to speech |
| `video_name` | string | Yes | Name for the output video file |
| `show_subtitles` | boolean | No | Enable/disable subtitles (default: true) |
| `selected_background` | string | No | Background image selection |
| `video_format` | string | No | Video format: "portrait" or "landscape" |

*Required if not providing audio_file or audio_url

## 📐 Video Specifications

### Portrait Format
- **Dimensions:** 1080x1920 (9:16 aspect ratio)
- **Optimized for:** Mobile devices, social media
- **Platforms:** Instagram Stories, TikTok, YouTube Shorts, Snapchat

### Landscape Format
- **Dimensions:** 1920x1080 (16:9 aspect ratio)
- **Optimized for:** Desktop, traditional video platforms
- **Platforms:** YouTube, Vimeo, LinkedIn, Facebook

## 🎤 Voice Settings

- **Voice ID:** `ftDdhfYtmfGP0tFlBYA1`
- **Model:** ElevenLabs Monolingual v1
- **Quality:** High-quality, natural-sounding speech

## 🧪 Testing

### Using cURL
```bash
curl -X POST http://localhost:5002/process_and_generate_video \
  -H "Content-Type: application/json" \
  -d '{
    "text_script": "Your text content here for portrait video generation.",
    "video_name": "test_portrait_video",
    "show_subtitles": true,
    "video_format": "portrait"
  }'
```

### Using Python
```python
import requests

data = {
    "text_script": "Your text content here for portrait video generation.",
    "video_name": "test_portrait_video",
    "show_subtitles": True,
    "video_format": "portrait"
}

response = requests.post(
    'http://localhost:5002/process_and_generate_video',
    json=data,
    headers={'Content-Type': 'application/json'}
)

print(f"Status: {response.status_code}")
print(f"Response: {response.text}")
```

### Using the Test Script
```bash
python3 test_portrait_video.py
```

## 📱 Best Practices for Portrait Videos

### Content Length
- **Short-form:** 15-60 seconds for TikTok, Instagram Reels
- **Medium-form:** 1-3 minutes for YouTube Shorts
- **Long-form:** 3-10 minutes for detailed content

### Text Optimization
- Use short, punchy sentences
- Include clear transitions between topics
- Keep paragraphs concise for better readability
- Use bullet points or numbered lists for structure

### Visual Considerations
- Text will be automatically formatted for portrait layout
- Subtitles are optimized for mobile viewing
- Background images are scaled appropriately
- Content is centered for optimal mobile viewing

## 🎬 Output

The generated video will be saved in the `uploads/` folder with the format:
`{video_name}_video.mp4`

## ✅ Success Response

```json
{
  "status": "success",
  "message": "Video generated successfully",
  "video_file": "digital_marketing_portrait_video.mp4"
}
```

## ❌ Error Response

```json
{
  "error": "Error message describing the issue"
}
``` 