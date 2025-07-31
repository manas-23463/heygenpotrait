#!/usr/bin/env python3
"""
Test script to demonstrate the new horizontal split layouts for portrait slides
"""

from portrait_slide_generator import PortraitSlideGenerator
import os

def test_horizontal_layouts():
    """Test the horizontal split layouts"""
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
        'subtitle': 'Modern Marketing Techniques',
        'question': 'What marketing channel drives the most ROI?'
    }
    
    # Test the horizontal split formats
    horizontal_formats = {
        'P2': 'Image (Top 1/2) + Title + Bullets (Bottom 1/2)',
        'P3': 'Image (Top 1/2) + Title + Bullets (Bottom 1/2)'
    }
    
    print("Testing Horizontal Split Layouts:")
    print("=" * 50)
    
    for format_id, description in horizontal_formats.items():
        print(f"\n{format_id}: {description}")
        
        # Create test image path (use a sample background if available)
        test_image_path = None
        if os.path.exists("background/1.jpg"):
            test_image_path = "background/1.jpg"
        
        # Add image to test data
        test_data_with_image = test_data.copy()
        if test_image_path:
            test_data_with_image['image_path'] = test_image_path
        
        # Generate the slide
        output_path = f"test_horizontal_{format_id}.png"
        generator.export_portrait_image(format_id, test_data_with_image, output_path)
        print(f"  ✓ Generated: {output_path}")
    
    print(f"\nAll horizontal layouts tested successfully!")
    print("Check the generated PNG files to see the new layouts.")

if __name__ == "__main__":
    test_horizontal_layouts() 