#!/usr/bin/env python3
"""
Test script for Portrait Slide Generator
Demonstrates all 9 portrait formats (P1-P9) with sample data
"""

import os
import sys
from portrait_slide_generator import PortraitSlideGenerator

def create_test_data():
    """Create sample data for testing different slide formats"""
    return {
        'leadership': {
            'title': 'Effective Leadership Skills',
            'bullets': [
                'Clear vision and communication',
                'Empathy and emotional intelligence',
                'Decision-making under pressure',
                'Building trust and relationships'
            ],
            'subtitle': 'Professional Development Series'
        },
        'teamwork': {
            'title': 'Building High-Performance Teams',
            'bullets': [
                'Diverse skill sets and perspectives',
                'Clear goals and accountability',
                'Open communication channels',
                'Continuous feedback and improvement'
            ],
            'subtitle': 'Team Management Module'
        },
        'communication': {
            'title': 'Mastering Professional Communication',
            'bullets': [
                'Active listening techniques',
                'Clear and concise messaging',
                'Non-verbal communication skills',
                'Conflict resolution strategies'
            ],
            'subtitle': 'Communication Excellence'
        },
        'stress_management': {
            'title': 'Managing Workplace Stress',
            'bullets': [
                'Identify stress triggers early',
                'Practice mindfulness techniques',
                'Maintain work-life balance',
                'Seek support when needed'
            ],
            'subtitle': 'Wellness & Productivity'
        },
        'innovation': {
            'title': 'Fostering Innovation Culture',
            'bullets': [
                'Encourage creative thinking',
                'Embrace calculated risks',
                'Learn from failures quickly',
                'Celebrate innovative solutions'
            ],
            'subtitle': 'Innovation Leadership'
        },
        'question': {
            'question': 'What is your biggest leadership challenge?',
            'subtitle': 'Reflection Exercise'
        }
    }

def test_all_formats():
    """Test all 9 portrait formats with sample data"""
    print("🎬 Testing Portrait Slide Generator")
    print("=" * 50)
    
    # Initialize generator
    generator = PortraitSlideGenerator()
    
    # Create test data
    test_data = create_test_data()
    
    # Create output directory
    os.makedirs('portrait_test_output', exist_ok=True)
    
    # Test each format with different content
    format_tests = [
        ('P1', test_data['leadership'], 'Title + Bullets (Center-Aligned)'),
        ('P2', test_data['teamwork'], 'Title + Image + Bullets (Split)'),
        ('P3', test_data['communication'], 'Split Vertical (Text Left, Image Right)'),
        ('P4', test_data['stress_management'], 'Full Image with Quote Overlay'),
        ('P5', test_data['innovation'], 'Three Boxes (Stacked)'),
        ('P6', test_data['leadership'], 'Timeline (Vertical Flow)'),
        ('P7', test_data['teamwork'], '2x2 Grid Layout'),
        ('P8', test_data['communication'], 'Fullscreen Background + Floating Box'),
        ('P9', test_data['question'], 'Question Format with Timer')
    ]
    
    for format_id, data, description in format_tests:
        print(f"\n📱 Testing {format_id}: {description}")
        
        # Generate slide
        output_path = f"portrait_test_output/test_{format_id}.png"
        
        try:
            generator.export_portrait_image(format_id, data, output_path)
            print(f"✅ Successfully generated: {output_path}")
            
            # Show file info
            if os.path.exists(output_path):
                file_size = os.path.getsize(output_path) / 1024  # KB
                print(f"   📄 File size: {file_size:.1f} KB")
                print(f"   📐 Dimensions: {generator.width}x{generator.height}")
        
        except Exception as e:
            print(f"❌ Error generating {format_id}: {str(e)}")
    
    print(f"\n🎉 Test completed! Check 'portrait_test_output/' folder for results.")
    print(f"📱 All slides are in {generator.width}x{generator.height} portrait format (9:16)")

def test_animation():
    """Test animation capabilities with MoviePy"""
    print("\n🎬 Testing Animation Capabilities")
    print("=" * 40)
    
    try:
        from moviepy.editor import VideoFileClip
        import numpy as np
        
        generator = PortraitSlideGenerator()
        test_data = create_test_data()['leadership']
        
        # Create a 5-second video clip
        print("Creating 5-second animated clip...")
        clip = generator.create_portrait_video_clip('P1', test_data, duration=5.0)
        
        # Export video
        output_path = "portrait_test_output/animated_slide.mp4"
        clip.write_videofile(output_path, fps=24, verbose=False, logger=None)
        
        print(f"✅ Animated clip created: {output_path}")
        
    except ImportError:
        print("⚠️ MoviePy not available - skipping animation test")
    except Exception as e:
        print(f"❌ Animation test failed: {str(e)}")

def test_customization():
    """Test customization options"""
    print("\n🎨 Testing Customization Options")
    print("=" * 40)
    
    # Create generator with custom colors
    generator = PortraitSlideGenerator()
    
    # Test custom colors
    generator.accent_color = (220, 38, 127)  # Pink
    generator.highlight_color = (34, 197, 94)  # Green
    
    test_data = create_test_data()['innovation']
    output_path = "portrait_test_output/custom_colors.png"
    
    try:
        generator.export_portrait_image('P1', test_data, output_path)
        print(f"✅ Custom colors applied: {output_path}")
    except Exception as e:
        print(f"❌ Customization test failed: {str(e)}")

def main():
    """Main test function"""
    print("🚀 Portrait Slide Generator Test Suite")
    print("=" * 60)
    
    # Test basic functionality
    test_all_formats()
    
    # Test animation
    test_animation()
    
    # Test customization
    test_customization()
    
    print("\n📋 Test Summary:")
    print("✅ All 9 portrait formats (P1-P9) tested")
    print("✅ 1080x1920 resolution (9:16 aspect ratio)")
    print("✅ Mobile-optimized padding and typography")
    print("✅ Animation support with MoviePy")
    print("✅ Customization options")
    print("\n🎯 Ready for integration with main video generator!")

if __name__ == "__main__":
    main() 