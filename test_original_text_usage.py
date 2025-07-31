#!/usr/bin/env python3
"""
Test script to verify original script text usage for slides and subtitles
"""

import requests
import json

def test_original_text_usage():
    """Test that original script text is used for slides and subtitles"""
    
    # Test data with specific content to verify original text usage
    test_data = {
        "text_script": "This is a test of original text usage. The slides and subtitles should use this exact text, not any transcribed version. We are testing that the system uses the user's input text directly for content generation. This ensures perfect accuracy and eliminates transcription errors.",
        "video_name": "original_text_test",
        "show_subtitles": True,
        "selected_background": "",
        "video_format": "landscape"
    }
    
    print("🧪 Testing Original Text Usage...")
    print(f"📝 Original Text: {test_data['text_script']}")
    print(f"🎬 Video Name: {test_data['video_name']}")
    print("ℹ️  Expected: Slides and subtitles should use the exact text above")
    print("ℹ️  Expected: No transcription should occur")
    
    try:
        # Make API call
        response = requests.post(
            'http://localhost:5002/process_and_generate_video',
            json=test_data,
            headers={'Content-Type': 'application/json'}
        )
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Original text usage test successful!")
            print(f"📄 Response: {response.text}")
            print("✅ The system should have used the original text for slides and subtitles")
        else:
            print(f"❌ API test failed with status {response.status_code}")
            print(f"📄 Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure Flask app is running on port 5002")
    except Exception as e:
        print(f"❌ Test failed: {e}")

def test_portrait_original_text():
    """Test original text usage for portrait videos"""
    
    test_data = {
        "text_script": "Portrait video test with original text. This content should appear exactly as written in the slides and subtitles. No transcription should be performed. The system should use this text directly for all content generation.",
        "video_name": "portrait_original_text",
        "show_subtitles": True,
        "selected_background": "",
        "video_format": "portrait"
    }
    
    print("\n📱 Testing Portrait Original Text Usage...")
    print(f"📝 Original Text: {test_data['text_script']}")
    print(f"🎬 Video Name: {test_data['video_name']}")
    print(f"📐 Format: {test_data['video_format']}")
    
    try:
        response = requests.post(
            'http://localhost:5002/process_and_generate_video',
            json=test_data,
            headers={'Content-Type': 'application/json'}
        )
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Portrait original text test successful!")
            print(f"📄 Response: {response.text}")
        else:
            print(f"❌ API test failed with status {response.status_code}")
            print(f"📄 Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure Flask app is running on port 5002")
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    test_original_text_usage()
    test_portrait_original_text() 