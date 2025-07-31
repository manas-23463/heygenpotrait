#!/usr/bin/env python3
"""
Test script to verify that actual images are properly placed in the top half only
"""

from portrait_slide_generator import PortraitSlideGenerator
import os

def test_with_actual_image():
    """Test portrait slide generation with an actual image"""
    print("Testing Portrait Slide with Actual Image:")
    print("=" * 50)
    
    generator = PortraitSlideGenerator()
    
    # Test data
    test_data = {
        'title': 'Digital Marketing Strategies',
        'bullets': [
            'Social media engagement optimization',
            'Content marketing and SEO best practices',
            'Email marketing automation',
            'Analytics and performance tracking'
        ],
        'subtitle': 'Modern Marketing Techniques'
    }
    
    # Check if we have any background images available
    background_files = [f for f in os.listdir('background') if f.lower().endswith(('.jpg', '.png'))]
    
    if background_files:
        # Use a working background image (skip test_bg.jpg which is corrupted)
        working_images = [f for f in background_files if f != 'test_bg.jpg']
        if working_images:
            image_path = os.path.join('background', working_images[0])
            print(f"Using background image: {image_path}")
        else:
            print("❌ No working background images found.")
            return
        
        # Add image to test data
        test_data['image_path'] = image_path
        
        # Test P2 format (which should show image in top half only)
        output_path = "test_actual_image_P2.png"
        generator.export_portrait_image('P2', test_data, output_path)
        print(f"✅ Generated: {output_path}")
        
        # Test P3 format as well
        output_path = "test_actual_image_P3.png"
        generator.export_portrait_image('P3', test_data, output_path)
        print(f"✅ Generated: {output_path}")
        
        print("\n🎬 Test completed! Check the generated PNG files.")
        print("The images should be in the top half only, with white background and black text in the bottom half.")
        
    else:
        print("❌ No background images found in the 'background' folder.")
        print("Please add some images to test with.")

if __name__ == "__main__":
    test_with_actual_image() 