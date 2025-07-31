#!/usr/bin/env python3
"""
Test script to verify portrait slide generation with horizontal layouts
"""

from portrait_integration import EnhancedVideoGenerator
from PIL import Image
import os

def test_portrait_slide_generation():
    """Test that portrait slides are generated with horizontal layouts"""
    print("Testing Portrait Slide Generation:")
    print("=" * 50)
    
    # Initialize enhanced generator in portrait mode
    generator = EnhancedVideoGenerator(
        segments_folder="segments",
        transcripts_folder="transcripts",
        font_folder="circular-std-font-family",
        portrait_mode=True
    )
    
    print(f"✅ Generator initialized in portrait mode: {generator.width}x{generator.height}")
    
    # Test data that matches the slides.json format
    test_slides = [
        {
            'slide_number': 1,
            'format': 3,  # This should be converted to P3
            'title': 'Managing Overwhelm in the Workplace',
            'bullets': [
                'Growing list of tasks',
                'Clock is ticking',
                'Feeling overwhelmed',
                'Maintaining composure'
            ],
            'image_prompt': 'Test image prompt'
        },
        {
            'slide_number': 2,
            'format': 2,  # This should be converted to P2
            'title': 'Effective Time Management',
            'bullets': [
                'Importance of time management',
                'Preventing stress from taking over',
                'Balancing tasks without losing composure'
            ],
            'image_prompt': 'Test image prompt'
        }
    ]
    
    # Create a simple background image for testing
    background_img = Image.new('RGB', (generator.width, generator.height), (255, 255, 255))
    
    # Test each slide
    for i, slide_data in enumerate(test_slides):
        print(f"\n📄 Testing slide {i+1}:")
        print(f"   Original format: {slide_data['format']}")
        print(f"   Title: {slide_data['title']}")
        
        try:
            # Generate the slide image
            slide_image = generator.create_slide_image(
                slide_data, 
                current_time=0, 
                segment_start_time=0, 
                background_img=background_img
            )
            
            # Save the generated slide
            output_path = f"test_portrait_slide_{i+1}.png"
            slide_image.save(output_path)
            print(f"   ✅ Generated: {output_path}")
            
            # Check the format conversion
            if hasattr(slide_data, 'format'):
                print(f"   Converted format: {slide_data['format']}")
            
        except Exception as e:
            print(f"   ❌ Error generating slide: {e}")
    
    print(f"\n🎬 Portrait slide generation test completed!")
    print("Check the generated PNG files to verify horizontal layouts.")

if __name__ == "__main__":
    test_portrait_slide_generation() 