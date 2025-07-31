#!/usr/bin/env python3
"""
Test script for HeyGen API endpoints
"""

import requests
import json
import time

def test_heygen_avatar_api():
    """Test the HeyGen avatar API"""
    
    print("🧪 Testing HeyGen Avatar API")
    print("=" * 50)
    
    # API endpoint
    url = "http://localhost:5002/api/heygen_avatar"
    
    # Test data
    test_data = {
        "source_video": "uploads/finalvideo.mp4",
        "output_video": "final_with_heygen.mp4",
        "num_segments": 3,
        "segment_length": 8
    }
    
    print(f"📝 Test Data:")
    print(f"   Source Video: {test_data['source_video']}")
    print(f"   Output Video: {test_data['output_video']}")
    print(f"   Segments: {test_data['num_segments']}")
    print(f"   Segment Length: {test_data['segment_length']}")
    
    try:
        print(f"\n🚀 Sending POST request to {url}...")
        
        response = requests.post(
            url,
            json=test_data,
            headers={'Content-Type': 'application/json'},
            timeout=30
        )
        
        print(f"📊 Response Status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Success: {result.get('message', 'No message')}")
            print(f"📁 Output Video: {result.get('output_video', 'No path')}")
            print(f"📊 Segments: {result.get('segments', 'No segments')}")
                
        else:
            print(f"❌ Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Make sure the Flask app is running on localhost:5002")
    except requests.exceptions.Timeout:
        print("❌ Timeout: Request took too long")
    except Exception as e:
        print(f"❌ Error: {e}")



def test_heygen_with_different_content():
    """Test HeyGen with different types of content"""
    
    print("\n🧪 Testing HeyGen with Different Content Types")
    print("=" * 50)
    
    test_cases = [
        {
            "name": "Default Settings",
            "source_video": "uploads/finalvideo.mp4",
            "output_video": "final_with_heygen.mp4",
            "num_segments": 3,
            "segment_length": 8
        },
        {
            "name": "More Segments",
            "source_video": "uploads/finalvideo.mp4",
            "output_video": "final_with_heygen_4seg.mp4",
            "num_segments": 4,
            "segment_length": 6
        },
        {
            "name": "Longer Segments",
            "source_video": "uploads/finalvideo.mp4",
            "output_video": "final_with_heygen_long.mp4",
            "num_segments": 2,
            "segment_length": 12
        }
    ]
    
    url = "http://localhost:5002/api/heygen_avatar"
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📝 Test {i}: {test_case['name']}")
        print(f"Source: {test_case['source_video']}")
        print(f"Output: {test_case['output_video']}")
        
        test_data = {
            "source_video": test_case['source_video'],
            "output_video": test_case['output_video'],
            "num_segments": test_case['num_segments'],
            "segment_length": test_case['segment_length']
        }
        
        try:
            response = requests.post(
                url,
                json=test_data,
                headers={'Content-Type': 'application/json'},
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Success: {result.get('message', 'No message')}")
            else:
                print(f"❌ Error: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Error: {e}")
        
        # Wait a bit between requests
        time.sleep(2)

if __name__ == "__main__":
    print("🎬 HeyGen API Testing Suite")
    print("=" * 50)
    
    # Test 1: Basic HeyGen avatar API
    test_heygen_avatar_api()
    
    # Test 2: Different content types
    test_heygen_with_different_content()
    
    print("\n🎉 Testing completed!")
    print("📝 API Endpoint available:")
    print("   POST /api/heygen_avatar - Generate HeyGen avatar video") 