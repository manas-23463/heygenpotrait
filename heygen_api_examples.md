# HeyGen API Testing Examples

## API Endpoints

### 1. Generate HeyGen Avatar Video
**POST** `/api/heygen_avatar`

### 2. Check Video Status
**GET** `/api/heygen_status/<video_id>`

## Testing Examples

### Using curl

#### 1. Generate Avatar Video
```bash
curl -X POST http://localhost:5002/api/heygen_avatar \
  -H "Content-Type: application/json" \
  -d '{
    "script_text": "Hello! This is a test of the HeyGen avatar API. I am demonstrating how the system works with different types of content.",
    "avatar_id": "lisa",
    "voice_id": "lisa",
    "background_url": "",
    "video_name": "test_heygen_api"
  }'
```

#### 2. Check Video Status
```bash
curl -X GET http://localhost:5002/api/heygen_status/YOUR_VIDEO_ID
```

### Using Python requests

#### 1. Generate Avatar Video
```python
import requests
import json

url = "http://localhost:5002/api/heygen_avatar"
data = {
    "script_text": "Hello! This is a test of the HeyGen avatar API.",
    "avatar_id": "lisa",
    "voice_id": "lisa",
    "background_url": "",
    "video_name": "test_heygen_api"
}

response = requests.post(url, json=data)
result = response.json()
print(result)
```

#### 2. Check Video Status
```python
import requests

video_id = "YOUR_VIDEO_ID"
url = f"http://localhost:5002/api/heygen_status/{video_id}"

response = requests.get(url)
result = response.json()
print(result)
```

### Using JavaScript/Fetch

#### 1. Generate Avatar Video
```javascript
fetch('http://localhost:5002/api/heygen_avatar', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify({
        script_text: "Hello! This is a test of the HeyGen avatar API.",
        avatar_id: "lisa",
        voice_id: "lisa",
        background_url: "",
        video_name: "test_heygen_api"
    })
})
.then(response => response.json())
.then(data => console.log(data));
```

#### 2. Check Video Status
```javascript
fetch('http://localhost:5002/api/heygen_status/YOUR_VIDEO_ID')
.then(response => response.json())
.then(data => console.log(data));
```

## Response Format

### Success Response (Generate Video)
```json
{
    "success": true,
    "video_url": "https://api.heygen.com/video/...",
    "video_id": "video_123456",
    "message": "HeyGen avatar video generated successfully"
}
```

### Success Response (Check Status)
```json
{
    "status": "completed",
    "video_url": "https://api.heygen.com/video/...",
    "progress": 100
}
```

### Error Response
```json
{
    "error": "Error message here"
}
```

## Test Script

Run the test script to test all endpoints:

```bash
python3 test_heygen_api.py
```

## Notes

- Make sure the Flask app is running on `localhost:5002`
- Ensure your HeyGen API key is set in the `.env` file
- The `avatar_id` and `voice_id` should match available HeyGen avatars/voices
- Video generation may take some time, use the status endpoint to check progress 