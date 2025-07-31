#!/usr/bin/env python3

import os
import sys
from portrait_slide_generator import PortraitSlideGenerator

def test_subtitle_background():
    """Test subtitle background rendering in portrait slides"""
    
    # Initialize portrait slide generator
    generator = PortraitSlideGenerator()
    
    # Test data with subtitle
    test_data = {
        'title': 'Test Title',
        'bullets': ['First bullet point', 'Second bullet point with <highlight>highlighted text</highlight>'],
        'subtitle': 'And a single misstep can lead to unexpected consequences in the long run',
        'question': ''
    }
    
    # Test with image
    image_path = 'background/1.jpg'
    if os.path.exists(image_path):
        test_data['image_path'] = image_path
    
    # Generate test slide
    print("Generating portrait slide with subtitle background...")
    img = generator.render_portrait_slide('P2', test_data)
    
    # Save test image
    output_path = 'test_subtitle_background.png'
    img.save(output_path)
    print(f"Test image saved to: {output_path}")
    
    # Test without image (P1 format)
    print("Generating P1 format slide with subtitle background...")
    img_p1 = generator.render_portrait_slide('P1', test_data)
    
    output_path_p1 = 'test_subtitle_background_p1.png'
    img_p1.save(output_path_p1)
    print(f"P1 test image saved to: {output_path_p1}")
    
    print("Subtitle background test completed!")

if __name__ == "__main__":
    test_subtitle_background() 