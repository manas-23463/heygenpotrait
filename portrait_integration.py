"""
Portrait Format Integration for VideoGenerator
Extends the existing VideoGenerator to support portrait (9:16) formats
"""

import os
import json
from portrait_slide_generator import PortraitSlideGenerator
from video_generator import VideoGenerator

class EnhancedVideoGenerator(VideoGenerator):
    """Enhanced VideoGenerator with portrait format support"""
    
    def __init__(self, segments_folder, transcripts_folder, font_folder, portrait_mode=False):
        # Initialize base VideoGenerator
        super().__init__(segments_folder, transcripts_folder, font_folder)
        
        # Portrait mode settings
        self.portrait_mode = portrait_mode
        self.portrait_generator = PortraitSlideGenerator(font_folder) if portrait_mode else None
        
        # Override dimensions for portrait mode
        if portrait_mode:
            self.width = 1080
            self.height = 1920
            print(f"🎬 Portrait mode enabled: {self.width}x{self.height}")
    
    def create_slide_image(self, slide_dict, current_time, segment_start_time, slide_bullet_offset=0, background_img=None, subtitle_text=None, reveal_state=None, segment_duration=None):
        """Enhanced slide creation with portrait format support"""
        format_type = slide_dict.get('format', 1)
        
        # If in portrait mode, convert landscape format numbers to portrait format IDs
        if self.portrait_mode and isinstance(format_type, int):
            original_format = format_type
            format_type = convert_landscape_to_portrait_format(format_type)
            # Update the slide_dict with the converted format
            slide_dict = slide_dict.copy()
            slide_dict['format'] = format_type
            slide_dict['original_format'] = original_format  # Preserve original format for image loading
        
        # Check if this is a portrait format (P1-P9)
        if isinstance(format_type, str) and format_type.startswith('P'):
            return self._create_portrait_slide(slide_dict, current_time, segment_start_time, background_img, subtitle_text, segment_duration)
        else:
            # Use original landscape format logic
            return super().create_slide_image(slide_dict, current_time, segment_start_time, slide_bullet_offset, background_img, subtitle_text, reveal_state, segment_duration)
    
    def _create_portrait_slide(self, slide_dict, current_time, segment_start_time, background_img=None, subtitle_text=None, segment_duration=None):
        """Create portrait format slide"""
        if not self.portrait_mode or not self.portrait_generator:
            raise ValueError("Portrait mode not enabled")
        
        format_id = slide_dict.get('format', 'P1')
        title = slide_dict.get('title', '')
        bullets = slide_dict.get('bullets', [])
        image_prompt = slide_dict.get('image_prompt', '')
        
        # Prepare data for portrait generator
        data = {
            'title': title,
            'bullets': bullets,
            'subtitle': subtitle_text or '',
            'question': slide_dict.get('question', ''),
            'slide_number': slide_dict.get('slide_number', 1)
        }
        
        # Handle image loading for portrait formats
        if image_prompt:
            slide_number = slide_dict.get('slide_number', 1)
            
            # Try portrait format image first, then fall back to original landscape format
            ideogram_img_path = os.path.join('generated_images_ideogram', f'slide_{slide_number}_format_{format_id}.png')
            
            # If portrait format image doesn't exist, try the original landscape format number
            if not os.path.exists(ideogram_img_path):
                original_format = slide_dict.get('original_format', None)
                if original_format is None:
                    # Try to find the original format by reverse mapping
                    for landscape_format, portrait_format in [(1, 'P1'), (2, 'P2'), (3, 'P3'), (4, 'P4'), (5, 'P9')]:
                        if portrait_format == format_id:
                            original_format = landscape_format
                            break
                
                if original_format:
                    ideogram_img_path = os.path.join('generated_images_ideogram', f'slide_{slide_number}_format_{original_format}.png')
            
            if os.path.exists(ideogram_img_path):
                # Pass the image path to the data instead of loading the image here
                data['image_path'] = ideogram_img_path
        
        # Render portrait slide
        return self.portrait_generator.render_portrait_slide(
            format_id, data, None, current_time, segment_start_time, segment_duration
        )
    
    def generate_portrait_video(self, segments_file, word_srt_file, audio_file, output_file, show_subtitles=True, selected_background=None):
        """Generate portrait format video"""
        if not self.portrait_mode:
            raise ValueError("Portrait mode not enabled. Set portrait_mode=True when initializing.")
        
        print(f"🎬 Generating portrait video: {output_file}")
        print(f"📐 Dimensions: {self.width}x{self.height} (9:16)")
        
        # Use the same logic as landscape but with portrait dimensions
        return self.generate_video(segments_file, word_srt_file, audio_file, output_file, show_subtitles, selected_background)

def convert_landscape_to_portrait_format(landscape_format):
    """Convert landscape format numbers to portrait format IDs"""
    format_mapping = {
        1: 'P1',  # Title + Bullets -> P1 (Title + Bullets Center-Aligned)
        2: 'P2',  # Left text, right image -> P2 (Title + Image + Bullets)
        3: 'P3',  # Left image, right text -> P3 (Split Vertical)
        4: 'P4',  # Full image -> P4 (Full Image with Quote)
        5: 'P9',  # Heading only -> P9 (Question format)
    }
    return format_mapping.get(landscape_format, 'P1')

def update_segments_for_portrait(segments_file, output_file=None):
    """Update segments JSON to use portrait formats"""
    if output_file is None:
        output_file = segments_file.replace('.json', '_portrait.json')
    
    with open(segments_file, 'r', encoding='utf-8') as f:
        segments = json.load(f)
    
    # Convert each segment's slides to portrait format
    for segment in segments:
        if 'slides' in segment:
            for slide in segment['slides']:
                old_format = slide.get('format', 1)
                slide['format'] = convert_landscape_to_portrait_format(old_format)
    
    # Save updated segments
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(segments, f, indent=2, ensure_ascii=False)
    
    print(f"✅ Converted segments to portrait format: {output_file}")
    return output_file

def create_portrait_background(width=1080, height=1920, color=(255, 255, 255)):
    """Create a portrait background image"""
    from PIL import Image
    return Image.new('RGB', (width, height), color)

# Utility functions for working with portrait formats
def validate_portrait_format(format_id):
    """Validate portrait format ID"""
    valid_formats = ['P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8', 'P9']
    return format_id in valid_formats

def get_portrait_format_description(format_id):
    """Get description of portrait format"""
    descriptions = {
        'P1': 'Title + Bullets (Center-Aligned)',
        'P2': 'Image (Top 1/2) + Title + Bullets (Bottom 1/2)',
        'P3': 'Image (Top 1/2) + Title + Bullets (Bottom 1/2)',
        'P4': 'Image (Top 1/2) + Quote/Stat (Bottom 1/2)',
        'P5': '3 Boxes (Top to Bottom Stack)',
        'P6': 'Title + Timeline (Vertical Flow)',
        'P7': 'Title + 2x2 Grid',
        'P8': 'Image (Top 1/2) + Text Box (Bottom 1/2)',
        'P9': 'Ask a Question'
    }
    return descriptions.get(format_id, 'Unknown format')

# Example usage and integration
def example_portrait_integration():
    """Example of how to integrate portrait formats with existing system"""
    
    # 1. Convert existing segments to portrait format
    segments_file = "segments/example_segments.json"
    portrait_segments = update_segments_for_portrait(segments_file)
    
    # 2. Initialize enhanced video generator in portrait mode
    generator = EnhancedVideoGenerator(
        segments_folder="segments",
        transcripts_folder="transcripts", 
        font_folder="circular-std-font-family",
        portrait_mode=True
    )
    
    # 3. Generate portrait video
    generator.generate_portrait_video(
        segments_file=portrait_segments,
        word_srt_file="transcripts/example_words.srt",
        audio_file="uploads/example_audio.mp3",
        output_file="outputs/portrait_video.mp4"
    )
    
    print("✅ Portrait video generation complete!")

if __name__ == "__main__":
    # Run example integration
    example_portrait_integration() 