#!/usr/bin/env python3
"""
Test script for portrait video generation with text-to-speech
"""

import requests
import json

def test_portrait_video_generation():
    """Test portrait video generation with text-to-speech"""
    
    # Portrait video request data
    portrait_data = {
        "text_script": "Welcome to our comprehensive guide on digital marketing strategies. In today's competitive landscape, understanding your target audience is crucial for success. We'll explore key concepts including social media marketing, content creation, and data analytics. Let's dive into the fundamentals of building a strong online presence and driving meaningful engagement with your customers.",
        "video_name": "digital_marketing_portrait",
        "show_subtitles": True,
        "selected_background": "",
        "video_format": "portrait"
    }
    
    print("📱 Testing Portrait Video Generation...")
    print(f"📝 Text: {portrait_data['text_script'][:100]}...")
    print(f"🎬 Video Name: {portrait_data['video_name']}")
    print(f"📐 Format: {portrait_data['video_format']}")
    print("ℹ️  Note: Original script text will be used for slides and subtitles")
    
    try:
        # Make API call
        response = requests.post(
            'http://localhost:5002/process_and_generate_video',
            json=portrait_data,
            headers={'Content-Type': 'application/json'}
        )
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Portrait video generation test successful!")
            print(f"📄 Response: {response.text}")
        else:
            print(f"❌ API test failed with status {response.status_code}")
            print(f"📄 Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure Flask app is running on port 5002")
    except Exception as e:
        print(f"❌ Test failed: {e}")

def test_landscape_video_generation():
    """Test landscape video generation for comparison"""
    
    # Landscape video request data
    landscape_data = {
        "text_script": "Artificial intelligence is revolutionizing the way we work and live. From machine learning algorithms to natural language processing, AI technologies are transforming industries across the globe. Let's explore the key developments in AI and their impact on our future.",
        "video_name": "ai_landscape",
        "show_subtitles": True,
        "selected_background": "",
        "video_format": "landscape"
    }
    
    print("\n🖥️  Testing Landscape Video Generation...")
    print(f"📝 Text: {landscape_data['text_script'][:100]}...")
    print(f"🎬 Video Name: {landscape_data['video_name']}")
    print(f"📐 Format: {landscape_data['video_format']}")
    
    try:
        # Make API call
        response = requests.post(
            'http://localhost:5002/process_and_generate_video',
            json=landscape_data,
            headers={'Content-Type': 'application/json'}
        )
        
        print(f"📡 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Landscape video generation test successful!")
            print(f"📄 Response: {response.text}")
        else:
            print(f"❌ API test failed with status {response.status_code}")
            print(f"📄 Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection error: Make sure Flask app is running on port 5002")
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    # Test both portrait and landscape formats
    test_portrait_video_generation()
    test_landscape_video_generation() 