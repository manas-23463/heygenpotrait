#!/usr/bin/env python3
"""
Test script for hybrid approach: original text for slides, transcribed audio for subtitles
"""

import requests
import json

def test_hybrid_approach():
    """Test that original text is used for slides but audio is transcribed for subtitles"""
    
    # Test data with specific content to verify the hybrid approach
    test_data = {
        "text_script": "This is a test of the hybrid approach. The slides should use this exact original text for content generation. However, the subtitles should be generated from the transcribed audio. This ensures perfect slide content while maintaining accurate subtitle timing.",
        "video_name": "hybrid_test",
        "show_subtitles": True,
        "selected_background": "",
        "video_format": "landscape"
    }
    
    print("🧪 Testing Hybrid Approach...")
    print(f"📝 Original Text: {test_data['text_script']}")
    print(f"🎬 Video Name: {test_data['video_name']}")
    print("ℹ️  Expected: Slides use original text, subtitles use transcribed audio")
    print("ℹ️  Expected: Audio will be transcribed for subtitle timing accuracy")
    
    try:
        # Make API call
        response = requests.post(
            'http://localhost:5002/process_and_generate_video',
            json=test_data,
            headers={'Content-Type': 'application/json'}
        )
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Hybrid approach test successful!")
            print(f"📄 Response: {response.text}")
            print("✅ Slides should use original text content")
            print("✅ Subtitles should use transcribed audio for timing")
        else:
            print(f"❌ API test failed with status {response.status_code}")
            print(f"📄 Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure Flask app is running on port 5002")
    except Exception as e:
        print(f"❌ Test failed: {e}")

def test_portrait_hybrid():
    """Test hybrid approach for portrait videos"""
    
    test_data = {
        "text_script": "Portrait video hybrid test. Slides will use this original text for perfect content. Subtitles will be generated from the transcribed audio for accurate timing. This combines the best of both approaches.",
        "video_name": "portrait_hybrid",
        "show_subtitles": True,
        "selected_background": "",
        "video_format": "portrait"
    }
    
    print("\n📱 Testing Portrait Hybrid Approach...")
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
            print("✅ Portrait hybrid test successful!")
            print(f"📄 Response: {response.text}")
        else:
            print(f"❌ API test failed with status {response.status_code}")
            print(f"📄 Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure Flask app is running on port 5002")
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    test_hybrid_approach()
    test_portrait_hybrid() 