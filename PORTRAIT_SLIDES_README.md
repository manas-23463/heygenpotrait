# Portrait Slide Generator (9:16 Format)

A comprehensive portrait slide generation system that creates mobile-optimized slides in 9:16 aspect ratio (1080x1920) - perfect for Instagram Reels, TikTok, and mobile-first content.

## 🎯 Features

- **9 Portrait Formats** (P1-P9) with distinct layouts
- **Mobile-Optimized** with 15% safe padding
- **Large Typography** (40pt+) for mobile readability
- **Seamless Integration** with existing video generator
- **Animation Support** with MoviePy
- **Customizable** colors, fonts, and layouts

## 📐 Output Specifications

- **Resolution**: 1080x1920 (9:16 aspect ratio)
- **Safe Padding**: 15% top/bottom, 10% sides
- **Font Sizes**: 40pt+ for all main text
- **Format**: PNG images or MP4 videos
- **Optimized for**: Mobile devices, Instagram Reels, TikTok

## 🎨 Portrait Format Definitions

### P1 – Title + Bullets (Center-Aligned)
- Large bold title at top center
- 3–5 bullets vertically centered
- Optional subtitle/logo at bottom

### P2 – Title + Image (Top Half) + Bullets (Bottom Half)
- Top half: image with title overlay
- Bottom half: 3–4 bullets
- Semi-transparent overlay for readability

### P3 – Title + Bullets Left, Image Right (Split Vertically)
- Left 60%: title + bullets
- Right 40%: vertical image
- Clean split layout

### P4 – Full Image with Quote/Stat Overlay
- Full-screen background image
- Centered quote with semi-transparent overlay
- Perfect for impactful statements

### P5 – 3 Boxes (Top to Bottom Stack)
- Title at top
- 3 stacked boxes with rounded corners
- Each box contains heading + text

### P6 – Title + Timeline (Vertical Flow)
- Title at top
- 3–4 vertical steps with numbered circles
- Connecting lines between steps

### P7 – Title + 2x2 Grid
- Title at top
- 4 cards in 2x2 grid layout
- Each card with icon/image + text

### P8 – Full-Screen Background + Floating Text Box
- Full-screen background image/video
- Floating text box (bottom-left) with bullets
- Semi-transparent overlay

### P9 – Ask a Question
- Centered bold question
- Optional animated timer bar
- Perfect for engagement

## 🚀 Quick Start

### 1. Basic Usage

```python
from portrait_slide_generator import PortraitSlideGenerator

# Initialize generator
generator = PortraitSlideGenerator()

# Create slide data
data = {
    'title': 'Building Effective Teams',
    'bullets': [
        'Clear communication channels',
        'Defined roles and responsibilities',
        'Regular feedback and recognition'
    ],
    'subtitle': 'Professional Development Series'
}

# Generate slide
generator.export_portrait_image('P1', data, 'output_slide.png')
```

### 2. Integration with Existing System

```python
from portrait_integration import EnhancedVideoGenerator

# Initialize enhanced generator with portrait mode
generator = EnhancedVideoGenerator(
    segments_folder="segments",
    transcripts_folder="transcripts",
    font_folder="circular-std-font-family",
    portrait_mode=True  # Enable portrait mode
)

# Generate portrait video
generator.generate_portrait_video(
    segments_file="segments/example_portrait.json",
    word_srt_file="transcripts/example_words.srt",
    audio_file="uploads/example_audio.mp3",
    output_file="outputs/portrait_video.mp4"
)
```

### 3. Convert Existing Content

```python
from portrait_integration import update_segments_for_portrait

# Convert landscape segments to portrait format
portrait_segments = update_segments_for_portrait("segments/landscape_segments.json")
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
python test_portrait_slides.py
```

This will:
- ✅ Test all 9 portrait formats
- ✅ Generate sample slides
- ✅ Test animation capabilities
- ✅ Test customization options
- ✅ Create output in `portrait_test_output/` folder

## 🎬 Animation Support

Create animated video clips:

```python
# Create 5-second animated clip
clip = generator.create_portrait_video_clip('P1', data, duration=5.0)

# Export as MP4
clip.write_videofile('animated_slide.mp4', fps=24)
```

## 🎨 Customization

### Colors
```python
generator.accent_color = (220, 38, 127)  # Pink
generator.highlight_color = (34, 197, 94)  # Green
```

### Fonts
```python
# Custom font sizes
generator.title_size = 72
generator.body_size = 48
```

### Background Images
```python
from PIL import Image

# Load custom background
background = Image.open('custom_bg.jpg')
generator.export_portrait_image('P1', data, 'output.png', background)
```

## 📁 File Structure

```
portrait_slide_generator.py    # Main portrait slide generator
portrait_integration.py        # Integration with existing system
test_portrait_slides.py        # Comprehensive test suite
PORTRAIT_SLIDES_README.md      # This documentation
portrait_test_output/          # Test output folder
```

## 🔧 Technical Details

### Dependencies
- **Pillow**: Image processing and text rendering
- **MoviePy**: Video creation and animation
- **NumPy**: Array operations for video frames

### Font Requirements
- CircularStd-Book.ttf (regular text)
- CircularStd-Bold.ttf (titles and emphasis)

### Image Handling
- Automatic center-crop and resize
- Support for various input formats
- Optimized for 9:16 aspect ratio

## 📊 Performance

- **Image Generation**: ~0.5-1 second per slide
- **Video Generation**: ~2-5 seconds per slide (depending on duration)
- **Memory Usage**: ~50-100MB for typical slides
- **File Sizes**: 100-500KB per PNG, 1-5MB per MP4

## 🎯 Use Cases

### Social Media Content
- Instagram Reels
- TikTok videos
- YouTube Shorts
- LinkedIn posts

### Educational Content
- Mobile learning modules
- Quick tips and tutorials
- Knowledge sharing
- Training materials

### Marketing
- Product demos
- Brand storytelling
- Customer testimonials
- Promotional content

## 🔄 Migration from Landscape

### Automatic Conversion
```python
# Convert existing landscape segments
portrait_segments = update_segments_for_portrait("landscape_segments.json")

# Format mapping:
# 1 (Title + Bullets) → P1
# 2 (Left text, right image) → P2  
# 3 (Left image, right text) → P3
# 4 (Full image) → P4
# 5 (Heading only) → P9
```

### Manual Format Selection
```python
# Use specific portrait formats
slide_data = {
    'format': 'P6',  # Timeline format
    'title': 'Project Timeline',
    'bullets': ['Phase 1', 'Phase 2', 'Phase 3']
}
```

## 🛠️ Troubleshooting

### Common Issues

1. **Font Not Found**
   ```python
   # Use fallback fonts
   generator = PortraitSlideGenerator(font_folder="path/to/fonts")
   ```

2. **Image Loading Errors**
   ```python
   # Check file paths
   if os.path.exists(image_path):
       # Process image
   ```

3. **Memory Issues**
   ```python
   # Reduce image quality for large batches
   generator.export_portrait_image(..., quality=85)
   ```

### Performance Tips

- Use appropriate image sizes (1080x1920 or larger)
- Optimize text length for mobile viewing
- Test on actual mobile devices
- Use consistent branding colors

## 📈 Future Enhancements

- [ ] Template system for custom layouts
- [ ] Advanced animations (fade-in, slide transitions)
- [ ] Brand kit integration
- [ ] Batch processing optimization
- [ ] Real-time preview generation

## 🤝 Contributing

1. Test your changes with `test_portrait_slides.py`
2. Ensure mobile compatibility
3. Follow existing code style
4. Update documentation

## 📄 License

This module extends the existing video generation system and follows the same license terms.

---

**Ready to create stunning portrait content?** 🎬📱

Start with `python test_portrait_slides.py` to see all formats in action! 