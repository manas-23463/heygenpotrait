#!/usr/bin/env python3
"""
Test script for text-to-speech functionality
"""

import requests
import json

def test_text_to_speech_api():
    """Test the text-to-speech functionality via API"""
    
    # Test data with longer script for better testing
    test_data = {
        "text_script": "Welcome to our presentation on artificial intelligence. Today we will explore the fascinating world of AI and its impact on modern technology. Machine learning algorithms are transforming how we process data and make decisions. The future of AI holds incredible possibilities for innovation and growth.",
        "video_name": "test_tts_video",
        "show_subtitles": True,
        "selected_background": "",
        "video_format": "landscape"
    }
    
    print("🧪 Testing Text-to-Speech API...")
    print(f"📝 Text: {test_data['text_script'][:100]}...")
    print(f"🎬 Video Name: {test_data['video_name']}")
    print("ℹ️  Note: Original script text will be used for slides and subtitles (no transcription)")
    
    try:
        # Make API call
        response = requests.post(
            'http://localhost:5002/process_and_generate_video',
            json=test_data,
            headers={'Content-Type': 'application/json'}
        )
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Text-to-speech API test successful!")
            print(f"📄 Response: {response.text}")
        else:
            print(f"❌ API test failed with status {response.status_code}")
            print(f"📄 Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure Flask app is running on port 5002")
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    test_text_to_speech_api() 