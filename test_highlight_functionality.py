#!/usr/bin/env python3
"""
Test script to verify highlight functionality in portrait slides
"""

from portrait_slide_generator import PortraitSlideGenerator
import os

def test_highlight_functionality():
    """Test that highlight tags are properly rendered with yellow background"""
    print("Testing Highlight Functionality:")
    print("=" * 50)
    
    generator = PortraitSlideGenerator()
    
    # Test data with highlight tags (matching the format from slides.json)
    test_data = {
        'title': 'Effective Time Management',
        'bullets': [
            '<highlight>Growing list of tasks</highlight>',
            '<highlight>Time pressure</highlight> can lead to feeling overwhelmed',
            'Manage tasks without losing <highlight>composure</highlight>',
            'Wise time management <highlight>reduces stress</highlight>'
        ],
        'subtitle': 'Professional Development Series'
    }
    
    # Test with image
    background_files = [f for f in os.listdir('background') if f.lower().endswith(('.jpg', '.png')) and f != 'test_bg.jpg']
    
    if background_files:
        image_path = os.path.join('background', background_files[0])
        test_data['image_path'] = image_path
        print(f"Using background image: {image_path}")
    
    # Test P2 format with highlights
    output_path = "test_highlight_P2.png"
    generator.export_portrait_image('P2', test_data, output_path)
    print(f"✅ Generated: {output_path}")
    
    # Test P3 format with highlights
    output_path = "test_highlight_P3.png"
    generator.export_portrait_image('P3', test_data, output_path)
    print(f"✅ Generated: {output_path}")
    
    print("\n🎬 Highlight test completed!")
    print("Check the generated PNG files to verify yellow highlights are working.")
    print("Highlighted words should have yellow background rectangles.")

if __name__ == "__main__":
    test_highlight_functionality() 