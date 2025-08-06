#!/usr/bin/env python3
"""
Audio-specific image generation workflow
"""

import os
import sys
import json
import subprocess
import shutil

def process_audio_file(audio_filename):
    """Process a specific audio file and generate unique images"""
    
    print(f"🎵 Processing audio: {audio_filename}")
    
    # Extract audio ID
    audio_id = audio_filename.replace('.mp3', '').replace('.wav', '').replace('.m4a', '')
    
    # Check if segments exist for this audio
    segments_file = f"{audio_id}_segments.json"
    segments_path = f"segments/{segments_file}"
    
    if not os.path.exists(segments_path):
        print(f"❌ No segments found for {audio_filename}")
        print("Please process the audio file first through the web interface")
        return False
    
    # Create audio-specific directories
    audio_images_dir = f"generated_images_ideogram_{audio_id}"
    audio_slides_file = f"segments/slides_{audio_id}.json"
    
    # Clean up old files for this audio
    if os.path.exists(audio_images_dir):
        shutil.rmtree(audio_images_dir)
    if os.path.exists(audio_slides_file):
        os.remove(audio_slides_file)
    
    os.makedirs(audio_images_dir, exist_ok=True)
    
    # Generate slides.json for this audio
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from app_fastapi import generate_slide_json_content
        
        with open(segments_path, 'r', encoding='utf-8') as f:
            segments_data = json.load(f)
        
        slides = []
        total_segments = len(segments_data['segments'])
        previous_format = None
        
        for i, segment in enumerate(segments_data['segments']):
            percent = int((i+1)/total_segments*100)
            print(f"📝 Generating slide {i+1}/{total_segments} ({percent}%)")
            
            slide_json = generate_slide_json_content(
                segment_text=segment['text'],
                segment_index=i,
                segment_duration=segment['duration'],
                previous_format=previous_format
            )
            previous_format = slide_json.get('format', previous_format)
            slides.append(slide_json)
        
        # Save audio-specific slides.json
        with open(audio_slides_file, 'w', encoding='utf-8') as f:
            json.dump(slides, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Generated slides for {audio_filename}")
        
        # Generate images for this audio
        print("🎨 Generating images...")
        
        # Temporarily copy slides.json to main location
        shutil.copy(audio_slides_file, 'segments/slides.json')
        
        # Generate images
        result = subprocess.run([sys.executable, 'generate_images_ideogram_optimized.py'], 
                              capture_output=True, text=True)
        
        if result.returncode == 0:
            # Move images to audio-specific directory
            if os.path.exists('generated_images_ideogram'):
                for file in os.listdir('generated_images_ideogram'):
                    if file.endswith('.png'):
                        shutil.move(f'generated_images_ideogram/{file}', f'{audio_images_dir}/{file}')
            
            print(f"✅ Generated {len(slides)} images for {audio_filename}")
            print(f"📁 Images saved in: {audio_images_dir}")
            return True
        else:
            print(f"❌ Image generation failed: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Error processing {audio_filename}: {e}")
        return False

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 audio_workflow.py <audio_filename>")
        sys.exit(1)
    
    audio_filename = sys.argv[1]
    process_audio_file(audio_filename)
