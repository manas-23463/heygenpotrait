import os
import json
import math
import random
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import ImageClip, CompositeVideoClip, TextClip
import numpy as np

class PortraitSlideGenerator:
    """Portrait slide generator for 9:16 format (1080x1920) - ideal for mobile/Instagram Reels"""
    
    def __init__(self, font_folder="circular-std-font-family"):
        self.width = 1080
        self.height = 1920
        self.safe_padding_top = int(self.height * 0.15)
        self.safe_padding_bottom = int(self.height * 0.15)
        self.safe_padding_sides = int(self.width * 0.12)
        self.safe_width = self.width - (2 * self.safe_padding_sides)
        self.safe_height = self.height - self.safe_padding_top - self.safe_padding_bottom
        self.font_folder = font_folder
        self.font_path = os.path.join(font_folder, "CircularStd-Book.ttf")
        self.bold_font_path = os.path.join(font_folder, "CircularStd-Bold.ttf")
        self.title_size = 64
        self.subtitle_size = 48
        self.body_size = 44
        self.small_size = 36
        self.background_color = (255, 255, 255)
        self.text_color = (0, 0, 0)
        self.accent_color = (59, 130, 246)
        self.highlight_color = (255, 215, 0)
        self.divider_color = (128, 0, 255)  # Purple
        try:
            self.title_font = ImageFont.truetype(self.bold_font_path, self.title_size)
            self.subtitle_font = ImageFont.truetype(self.font_path, self.subtitle_size)
            self.body_font = ImageFont.truetype(self.font_path, self.body_size)
            self.small_font = ImageFont.truetype(self.font_path, self.small_size)
        except:
            self.title_font = ImageFont.load_default()
            self.subtitle_font = ImageFont.load_default()
            self.body_font = ImageFont.load_default()
            self.small_font = ImageFont.load_default()

    def _wrap_text(self, text, font, max_width, draw):
        safe_max_width = int(max_width * 0.95)
        words = text.split()
        lines = []
        current_line = ''
        for word in words:
            test_line = current_line + (' ' if current_line else '') + word
            bbox = draw.textbbox((0, 0), test_line, font=font)
            w = bbox[2] - bbox[0]
            if w <= safe_max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        if current_line:
            lines.append(current_line)
        return lines

    def _center_crop_cover(self, img, target_width, target_height):
        img_ratio = img.width / img.height
        target_ratio = target_width / target_height
        if img_ratio > target_ratio:
            new_width = int(img.height * target_ratio)
            left = (img.width - new_width) // 2
            img = img.crop((left, 0, left + new_width, img.height))
        else:
            new_height = int(img.width / target_ratio)
            top = (img.height - new_height) // 2
            img = img.crop((0, top, img.width, top + new_height))
        return img.resize((target_width, target_height), Image.Resampling.LANCZOS)

    def _create_rounded_rectangle(self, draw, bbox, radius, fill, outline=None):
        """Draw rounded rectangle"""
        x1, y1, x2, y2 = bbox
        draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=fill, outline=outline)

    def _draw_text_with_background(self, draw, text, position, font, text_color, bg_color=None, padding=10):
        """Draw text with optional background"""
        x, y = position
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        # Ensure text stays within safe bounds
        x = max(self.safe_padding_sides, min(x, self.width - self.safe_padding_sides - text_width))
        y = max(self.safe_padding_top, min(y, self.height - self.safe_padding_bottom - text_height))
        
        if bg_color:
            bg_rect = [
                x - padding, y - padding,
                x + text_width + padding, y + text_height + padding
            ]
            # Ensure background also stays within bounds
            bg_rect[0] = max(0, bg_rect[0])
            bg_rect[1] = max(0, bg_rect[1])
            bg_rect[2] = min(self.width, bg_rect[2])
            bg_rect[3] = min(self.height, bg_rect[3])
            self._create_rounded_rectangle(draw, bg_rect, 8, bg_color)
        
        draw.text((x, y), text, fill=text_color, font=font)
        return text_width, text_height
    
    def _ensure_safe_position(self, x, y, text_width, text_height):
        """Ensure text position is within safe bounds"""
        safe_x = max(self.safe_padding_sides, min(x, self.width - self.safe_padding_sides - text_width))
        safe_y = max(self.safe_padding_top, min(y, self.height - self.safe_padding_bottom - text_height))
        return safe_x, safe_y
    
    def _draw_subtitle(self, img, subtitle_text):
        """Draw subtitle with solid light gray rounded background, centered text"""
        if not subtitle_text:
            return
        draw = ImageDraw.Draw(img, 'RGB')
        margin = 60
        max_width = self.width - 2 * margin
        font = self.subtitle_font
        # Wrap subtitle if needed
        words = subtitle_text.split()
        lines = []
        current_line = ''
        for word in words:
            test_line = current_line + (' ' if current_line else '') + word
            bbox = draw.textbbox((0, 0), test_line, font=font)
            w = bbox[2] - bbox[0]
            if w <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = word
        if current_line:
            lines.append(current_line)
        # Draw background rectangle
        total_height = len(lines) * (font.size + 8) - 8
        y = self.height - margin - total_height
        max_line_width = max(draw.textbbox((0,0), line, font=font)[2] - draw.textbbox((0,0), line, font=font)[0] for line in lines)
        x = (self.width - max_line_width) // 2 - 20
        rect_w = max_line_width + 40
        rect_h = total_height + 20
        rect_y = y - 10
        # Draw solid light gray rounded rectangle background (no border, no white)
        draw.rounded_rectangle([x, rect_y, x+rect_w, rect_y+rect_h], radius=18, fill=(224,224,224))
        # Draw lines on top
        y_line = y
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=font)
            w = bbox[2] - bbox[0]
            x_line = (self.width - w) // 2
            draw.text((x_line, y_line), line, fill=(0,0,0), font=font)
            y_line += font.size + 8

    def _ken_burns_half(self, sample_img, base_w, base_h, current_time, segment_start_time, segment_duration, slide_number):
        import random
        duration = segment_duration if segment_duration is not None else 8
        t = current_time - segment_start_time
        t = max(0, min(t, duration))
        random.seed(slide_number)
        effect_types = [
            'zoom_in', 'zoom_out', 'pan_left', 'pan_right', 'pan_up', 'pan_down',
            'diag_tl_br', 'diag_tr_bl', 'diag_bl_tr', 'diag_br_tl'
        ]
        effect = random.choice(effect_types)
        progress = t / max(duration, 0.01)
        crop_scale_start = 1.12
        crop_scale_end = 1.02
        if effect == 'zoom_in':
            scale = crop_scale_start - (crop_scale_start - crop_scale_end) * progress
            crop_w = int(base_w * scale)
            crop_h = int(base_h * scale)
            img_crop = self._center_crop_cover(sample_img, crop_w, crop_h)
            sample_img_cropped = img_crop
        elif effect == 'zoom_out':
            scale = crop_scale_end + (crop_scale_start - crop_scale_end) * progress
            crop_w = int(base_w * scale)
            crop_h = int(base_h * scale)
            img_crop = self._center_crop_cover(sample_img, crop_w, crop_h)
            sample_img_cropped = img_crop
        else:
            crop_w = int(base_w * crop_scale_start)
            crop_h = int(base_h * crop_scale_start)
            img_crop = self._center_crop_cover(sample_img, crop_w, crop_h)
            max_dx = crop_w - base_w
            max_dy = crop_h - base_h
            if effect == 'pan_left':
                dx = int(max_dx * progress)
                dy = 0
            elif effect == 'pan_right':
                dx = int(max_dx * (1 - progress))
                dy = 0
            elif effect == 'pan_up':
                dx = 0
                dy = int(max_dy * progress)
            elif effect == 'pan_down':
                dx = 0
                dy = int(max_dy * (1 - progress))
            elif effect == 'diag_tl_br':
                dx = int(max_dx * progress)
                dy = int(max_dy * progress)
            elif effect == 'diag_tr_bl':
                dx = int(max_dx * (1 - progress))
                dy = int(max_dy * progress)
            elif effect == 'diag_bl_tr':
                dx = int(max_dx * progress)
                dy = int(max_dy * (1 - progress))
            elif effect == 'diag_br_tl':
                dx = int(max_dx * (1 - progress))
                dy = int(max_dy * (1 - progress))
            else:
                dx = max_dx // 2
                dy = max_dy // 2
            sample_img_cropped = img_crop.crop((dx, dy, dx + base_w, dy + base_h))
        if sample_img_cropped.mode != 'RGB':
            sample_img_cropped = sample_img_cropped.convert('RGB')
        return sample_img_cropped

    def render_portrait_slide(self, format_id, data, background_img=None, current_time=0, segment_start_time=0, segment_duration=None):
        img = Image.new('RGB', (self.width, self.height), self.background_color)  # Use RGB mode to avoid alpha issues
        draw = ImageDraw.Draw(img, 'RGB')
        title = data.get('title', '')
        bullets = data.get('bullets', [])
        image_path = data.get('image_path', None)
        subtitle = data.get('subtitle', '')
        question = data.get('question', '')
        slide_number = data.get('slide_number', 0)
        
        # Load image if provided
        sample_img = None
        if background_img:
            sample_img = background_img
        elif image_path and os.path.exists(image_path):
            sample_img = Image.open(image_path)
        
        # Route to specific format methods
        if format_id == 'P1':
            return self._render_p1_title_bullets(draw, title, bullets, subtitle)
        elif format_id == 'P2':
            return self._render_p2_title_image_bullets(draw, title, bullets, sample_img, subtitle, current_time, segment_start_time, segment_duration, slide_number)
        elif format_id == 'P3':
            return self._render_p3_split_horizontal(draw, title, bullets, sample_img, subtitle, current_time, segment_start_time, segment_duration, slide_number)
        elif format_id == 'P4':
            return self._render_p4_full_image_quote(draw, title, bullets, sample_img, subtitle)
        elif format_id == 'P5':
            return self._render_p5_three_boxes(draw, title, bullets, subtitle)
        elif format_id == 'P6':
            return self._render_p6_timeline(draw, title, bullets, sample_img, subtitle, current_time, segment_start_time, segment_duration, slide_number)
        elif format_id == 'P7':
            return self._render_p7_2x2_grid(draw, title, bullets, sample_img, subtitle, current_time, segment_start_time, segment_duration, slide_number)
        elif format_id == 'P8':
            return self._render_p8_fullscreen_floating(draw, title, bullets, sample_img, subtitle, current_time, segment_start_time, segment_duration, slide_number)
        elif format_id == 'P9':
            return self._render_p9_question(draw, question, current_time, segment_start_time, subtitle)
        else:
            # Default fallback to unified 50/50 split
            return self._render_unified_50_50_split(draw, title, bullets, subtitle, sample_img, current_time, segment_start_time, segment_duration, data)
    
    def _render_unified_50_50_split(self, draw, title, bullets, subtitle, sample_img, current_time, segment_start_time, segment_duration, data):
        """Unified 50/50 split logic for fallback"""
        top_height = self.height // 2
        
        # Draw image in top half if present with Ken Burns effect
        if sample_img:
            import math, random
            # Use the true segment duration for Ken Burns
            duration = segment_duration if segment_duration is not None else 8
            t = current_time - segment_start_time
            t = max(0, min(t, duration))
            random.seed(data.get('slide_number', 0))
            # Randomly pick effect type and direction
            effect_types = [
                'zoom_in', 'zoom_out', 'pan_left', 'pan_right', 'pan_up', 'pan_down',
                'diag_tl_br', 'diag_tr_bl', 'diag_bl_tr', 'diag_br_tl'
            ]
            effect = random.choice(effect_types)
            progress = t / max(duration, 0.01)
            base_w, base_h = self.width, top_height
            # Use more conservative crop scale to prevent overflow
            crop_scale_start = 1.12
            crop_scale_end = 1.02
            # For zoom in/out, interpolate scale
            if effect == 'zoom_in':
                scale = crop_scale_start - (crop_scale_start - crop_scale_end) * progress
                crop_w = int(base_w * scale)
                crop_h = int(base_h * scale)
                img_crop = self._center_crop_cover(sample_img, crop_w, crop_h)
                sample_img_cropped = img_crop
            elif effect == 'zoom_out':
                scale = crop_scale_end + (crop_scale_start - crop_scale_end) * progress
                crop_w = int(base_w * scale)
                crop_h = int(base_h * scale)
                img_crop = self._center_crop_cover(sample_img, crop_w, crop_h)
                sample_img_cropped = img_crop
            else:
                # For pan/tilt/diagonal, always use crop_scale_start for full coverage
                crop_w = int(base_w * crop_scale_start)
                crop_h = int(base_h * crop_scale_start)
                img_crop = self._center_crop_cover(sample_img, crop_w, crop_h)
                # Pan/tilt/diagonal logic
                max_dx = crop_w - base_w
                max_dy = crop_h - base_h
                if effect == 'pan_left':
                    dx = int(max_dx * progress)
                    dy = 0
                elif effect == 'pan_right':
                    dx = int(max_dx * (1 - progress))
                    dy = 0
                elif effect == 'pan_up':
                    dx = 0
                    dy = int(max_dy * progress)
                elif effect == 'pan_down':
                    dx = 0
                    dy = int(max_dy * (1 - progress))
                elif effect == 'diag_tl_br':
                    dx = int(max_dx * progress)
                    dy = int(max_dy * progress)
                elif effect == 'diag_tr_bl':
                    dx = int(max_dx * (1 - progress))
                    dy = int(max_dy * progress)
                elif effect == 'diag_bl_tr':
                    dx = int(max_dx * progress)
                    dy = int(max_dy * (1 - progress))
                elif effect == 'diag_br_tl':
                    dx = int(max_dx * (1 - progress))
                    dy = int(max_dy * (1 - progress))
                else:
                    dx = max_dx // 2
                    dy = max_dy // 2
                sample_img_cropped = img_crop.crop((dx, dy, dx + base_w, dy + base_h))
            
            # Ensure the cropped image is in RGB mode
            if sample_img_cropped.mode != 'RGB':
                sample_img_cropped = sample_img_cropped.convert('RGB')
            draw._image.paste(sample_img_cropped, (0, 0))
        
        # Draw purple divider line
        draw.line([(0, top_height), (self.width, top_height)], fill=self.divider_color, width=4)
        
        # Draw text in bottom half (always on white)
        text_y = top_height + 80  # Increased padding to prevent title cutoff
        
        # Title
        if title:
            title_lines = self._wrap_text(title, self.title_font, self.safe_width, draw)
            for line in title_lines:
                x = self.safe_padding_sides
                draw.text((x, text_y), line, fill=self.text_color, font=self.title_font)
                text_y += self.title_font.size + 10
            text_y += 30
        
        # Bullets
        if bullets:
            for bullet in bullets:
                # Parse <highlight> tags in bullet
                import re
                m = re.search(r'<highlight>(.+?)</highlight>', bullet)
                if m:
                    highlight_word = m.group(1)
                    clean_bullet = re.sub(r'<highlight>(.+?)</highlight>', highlight_word, bullet)
                else:
                    highlight_word = None
                    clean_bullet = bullet
                
                # Wrap the bullet content (without the bullet point)
                bullet_lines = self._wrap_text(clean_bullet, self.body_font, self.safe_width - 20, draw)
                
                # Draw bullet point and content
                bullet_point = "• "
                bullet_point_width = draw.textbbox((0, 0), bullet_point, font=self.body_font)[2]
                
                for i, line in enumerate(bullet_lines):
                    x = self.safe_padding_sides
                    
                    if i == 0:
                        # First line: draw bullet point + content
                        full_line = bullet_point + line
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = full_line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x + w_pre
                            rect_y = text_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x, text_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre, text_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre + w_word, text_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x, text_y), full_line, fill=self.text_color, font=self.body_font)
                    else:
                        # Wrapped lines: align with text content (not bullet point)
                        x_aligned = x + bullet_point_width
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x_aligned + w_pre
                            rect_y = text_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x_aligned, text_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre, text_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre + w_word, text_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x_aligned, text_y), line, fill=self.text_color, font=self.body_font)
                    
                    text_y += self.body_font.size + 15
                text_y += 10
        
        # Subtitle (if present) - use proper subtitle rendering with background
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        
        return draw._image

    def _render_p1_title_bullets(self, draw, title, bullets, subtitle):
        """P1 – Title + Bullets (Text-only format) - Full White Background"""
        # Title at top left
        if title:
            title_lines = self._wrap_text(title, self.title_font, self.safe_width, draw)
            title_y = self.safe_padding_top + 50
            
            for line in title_lines:
                x = self.safe_padding_sides
                draw.text((x, title_y), line, fill=self.text_color, font=self.title_font)
                title_y += self.title_font.size + 10
            
            title_y += 80  # Space after title
        
        # Bullets with proper wrapping alignment
        if bullets:
            current_y = title_y
            
            for bullet in bullets:
                # Parse <highlight> tags in bullet
                import re
                m = re.search(r'<highlight>(.+?)</highlight>', bullet)
                if m:
                    highlight_word = m.group(1)
                    clean_bullet = re.sub(r'<highlight>(.+?)</highlight>', highlight_word, bullet)
                else:
                    highlight_word = None
                    clean_bullet = bullet
                
                # Wrap the bullet content (without the bullet point)
                bullet_lines = self._wrap_text(clean_bullet, self.body_font, self.safe_width - 20, draw)
                
                # Draw bullet point and content
                bullet_point = "• "
                bullet_point_width = draw.textbbox((0, 0), bullet_point, font=self.body_font)[2]
                
                for i, line in enumerate(bullet_lines):
                    x = self.safe_padding_sides
                    
                    if i == 0:
                        # First line: draw bullet point + content
                        full_line = bullet_point + line
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = full_line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x, current_y), full_line, fill=self.text_color, font=self.body_font)
                    else:
                        # Wrapped lines: align with text content (not bullet point)
                        x_aligned = x + bullet_point_width
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x_aligned + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x_aligned, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x_aligned, current_y), line, fill=self.text_color, font=self.body_font)
                    
                    current_y += self.body_font.size + 15
                current_y += 10
        
        # Subtitle at bottom - use proper subtitle rendering with background
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        
        return draw._image
    
    def _render_p2_title_image_bullets(self, draw, title, bullets, sample_img, subtitle, current_time=0, segment_start_time=0, segment_duration=None, slide_number=0):
        """P2 – Image (Top 1/2) + Title + Bullets (Bottom 1/2) - Portrait equivalent of landscape format 2"""
        # Top 1/2: image only (no overlay)
        top_height = self.height // 2
        
        if sample_img:
            # Resize and crop image for top 1/2 with Ken Burns effect
            img_cropped = self._ken_burns_half(sample_img, self.width, top_height, current_time, segment_start_time, segment_duration, slide_number)
            draw._image.paste(img_cropped, (0, 0))
        
        # Bottom 1/2: white background with title and bullets
        bottom_start_y = top_height + 80  # Increased padding to prevent title cutoff
        
        # Title in bottom half
        if title:
            title_lines = self._wrap_text(title, self.title_font, self.safe_width, draw)
            title_y = bottom_start_y
            
            for line in title_lines:
                x = self.safe_padding_sides
                draw.text((x, title_y), line, fill=self.text_color, font=self.title_font)
                title_y += self.title_font.size + 10
            
            title_y += 60  # Space after title
        
        # Bullets in bottom half with proper wrapping alignment
        if bullets:
            current_y = title_y
            
            for bullet in bullets:
                # Parse <highlight> tags in bullet
                import re
                m = re.search(r'<highlight>(.+?)</highlight>', bullet)
                if m:
                    highlight_word = m.group(1)
                    clean_bullet = re.sub(r'<highlight>(.+?)</highlight>', highlight_word, bullet)
                else:
                    highlight_word = None
                    clean_bullet = bullet
                
                # Wrap the bullet content (without the bullet point)
                bullet_lines = self._wrap_text(clean_bullet, self.body_font, self.safe_width - 20, draw)
                
                # Draw bullet point and content
                bullet_point = "• "
                bullet_point_width = draw.textbbox((0, 0), bullet_point, font=self.body_font)[2]
                
                for i, line in enumerate(bullet_lines):
                    x = self.safe_padding_sides
                    
                    if i == 0:
                        # First line: draw bullet point + content
                        full_line = bullet_point + line
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = full_line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x, current_y), full_line, fill=self.text_color, font=self.body_font)
                    else:
                        # Wrapped lines: align with text content (not bullet point)
                        x_aligned = x + bullet_point_width
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x_aligned + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x_aligned, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x_aligned, current_y), line, fill=self.text_color, font=self.body_font)
                    
                    current_y += self.body_font.size + 15
                current_y += 10
        
        # Subtitle
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        return draw._image
    
    def _render_p3_split_horizontal(self, draw, title, bullets, sample_img, subtitle, current_time=0, segment_start_time=0, segment_duration=None, slide_number=0):
        """P3 – Image (Top 1/2) + Title + Bullets (Bottom 1/2) - Portrait equivalent of landscape format 3"""
        # Top 1/2: image only
        top_height = self.height // 2
        
        if sample_img:
            # Resize and crop image for top 1/2 with Ken Burns effect
            img_cropped = self._ken_burns_half(sample_img, self.width, top_height, current_time, segment_start_time, segment_duration, slide_number)
            draw._image.paste(img_cropped, (0, 0))
        
        # Bottom 1/2: white background with title and bullets
        content_start_y = top_height + 80  # Increased padding to prevent title cutoff
        
        # Title
        if title:
            title_lines = self._wrap_text(title, self.title_font, self.safe_width, draw)
            title_y = content_start_y
            
            for line in title_lines:
                x = self.safe_padding_sides
                draw.text((x, title_y), line, fill=self.text_color, font=self.title_font)
                title_y += self.title_font.size + 10
            
            title_y += 60  # Space after title
        
        # Bullets with proper wrapping alignment
        if bullets:
            current_y = title_y
            
            for bullet in bullets:
                # Parse <highlight> tags in bullet
                import re
                m = re.search(r'<highlight>(.+?)</highlight>', bullet)
                if m:
                    highlight_word = m.group(1)
                    clean_bullet = re.sub(r'<highlight>(.+?)</highlight>', highlight_word, bullet)
                else:
                    highlight_word = None
                    clean_bullet = bullet
                
                # Wrap the bullet content (without the bullet point)
                bullet_lines = self._wrap_text(clean_bullet, self.body_font, self.safe_width - 20, draw)
                
                # Draw bullet point and content
                bullet_point = "• "
                bullet_point_width = draw.textbbox((0, 0), bullet_point, font=self.body_font)[2]
                
                for i, line in enumerate(bullet_lines):
                    x = self.safe_padding_sides
                    
                    if i == 0:
                        # First line: draw bullet point + content
                        full_line = bullet_point + line
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = full_line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x, current_y), full_line, fill=self.text_color, font=self.body_font)
                    else:
                        # Wrapped lines: align with text content (not bullet point)
                        x_aligned = x + bullet_point_width
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x_aligned + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x_aligned, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x_aligned, current_y), line, fill=self.text_color, font=self.body_font)
                    
                    current_y += self.body_font.size + 15
                current_y += 10
        
        # Subtitle
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        return draw._image
    
    def _render_p4_full_image_quote(self, draw, title, bullets, sample_img, subtitle):
        """P4 – Full Image Only - Portrait equivalent of landscape format 4"""
        # Full image (no split)
        if sample_img:
            img_w, img_h = sample_img.size
            canvas_w, canvas_h = self.width, self.height
            canvas_aspect = canvas_w / canvas_h
            img_aspect = img_w / img_h
            if img_aspect > canvas_aspect:
                # Image is wider (landscape), center-crop to portrait aspect
                new_w = int(img_h * canvas_aspect)
                left = (img_w - new_w) // 2
                sample_img = sample_img.crop((left, 0, left + new_w, img_h))
            elif img_aspect < canvas_aspect:
                # Image is taller, center-crop vertically (rare)
                new_h = int(img_w / canvas_aspect)
                top = (img_h - new_h) // 2
                sample_img = sample_img.crop((0, top, img_w, top + new_h))
            # Now resize to fit canvas
            img_resized = sample_img.resize((canvas_w, canvas_h), Image.Resampling.LANCZOS)
            draw._image.paste(img_resized, (0, 0))
        # No text overlay - just the image
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        return draw._image
    
    def _render_p5_three_boxes(self, draw, title, bullets, subtitle):
        """P5 – Centered Title Only - Portrait equivalent of landscape format 5"""
        # Centered title only
        if title:
            title_lines = self._wrap_text(title, self.title_font, self.safe_width, draw)
            total_title_height = len(title_lines) * (self.title_font.size + 10)
            title_y = (self.height - total_title_height) // 2
            
            for line in title_lines:
                bbox = draw.textbbox((0, 0), line, font=self.title_font)
                text_width = bbox[2] - bbox[0]
                x = (self.width - text_width) // 2
                draw.text((x, title_y), line, fill=self.text_color, font=self.title_font)
                title_y += self.title_font.size + 10
        
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        return draw._image
    
    def _render_p6_timeline(self, draw, title, bullets, sample_img, subtitle, current_time=0, segment_start_time=0, segment_duration=None, slide_number=0):
        """P6 – Top Text, Bottom Image (50/50 split) - Portrait equivalent of landscape format with swapped positions"""
        # Top 1/2: white background with title and bullets
        top_height = self.height // 2
        
        # Title in top half
        if title:
            title_lines = self._wrap_text(title, self.title_font, self.safe_width, draw)
            title_y = self.safe_padding_top + 50
            
            for line in title_lines:
                x = self.safe_padding_sides
                draw.text((x, title_y), line, fill=self.text_color, font=self.title_font)
                title_y += self.title_font.size + 10
            
            title_y += 60  # Space after title
        
        # Bullets in top half with proper wrapping alignment
        if bullets:
            current_y = title_y
            
            for bullet in bullets:
                # Parse <highlight> tags in bullet
                import re
                m = re.search(r'<highlight>(.+?)</highlight>', bullet)
                if m:
                    highlight_word = m.group(1)
                    clean_bullet = re.sub(r'<highlight>(.+?)</highlight>', highlight_word, bullet)
                else:
                    highlight_word = None
                    clean_bullet = bullet
                
                # Wrap the bullet content (without the bullet point)
                bullet_lines = self._wrap_text(clean_bullet, self.body_font, self.safe_width - 20, draw)
                
                # Draw bullet point and content
                bullet_point = "• "
                bullet_point_width = draw.textbbox((0, 0), bullet_point, font=self.body_font)[2]
                
                for i, line in enumerate(bullet_lines):
                    x = self.safe_padding_sides
                    
                    if i == 0:
                        # First line: draw bullet point + content
                        full_line = bullet_point + line
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = full_line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x, current_y), full_line, fill=self.text_color, font=self.body_font)
                    else:
                        # Wrapped lines: align with text content (not bullet point)
                        x_aligned = x + bullet_point_width
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x_aligned + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x_aligned, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x_aligned, current_y), line, fill=self.text_color, font=self.body_font)
                    
                    current_y += self.body_font.size + 15
                current_y += 10
        
        # Bottom 1/2: image with Ken Burns effect
        if sample_img:
            # Resize and crop image for bottom 1/2
            img_cropped = self._ken_burns_half(sample_img, self.width, top_height, current_time, segment_start_time, segment_duration, slide_number)
            draw._image.paste(img_cropped, (0, top_height))
        
        # Draw purple divider line
        draw.line([(0, top_height), (self.width, top_height)], fill=self.divider_color, width=4)
        
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        return draw._image
    
    def _render_p7_2x2_grid(self, draw, title, bullets, sample_img, subtitle, current_time=0, segment_start_time=0, segment_duration=None, slide_number=0):
        """P7 – Top Text (Centered), Bottom Image (50/50 split) - Alternative layout"""
        # Top 1/2: white background with centered title and bullets
        top_height = self.height // 2
        
        # Title in top half (centered)
        if title:
            title_lines = self._wrap_text(title, self.title_font, self.safe_width, draw)
            title_y = self.safe_padding_top + 50
            
            for line in title_lines:
                bbox = draw.textbbox((0, 0), line, font=self.title_font)
                text_width = bbox[2] - bbox[0]
                x = (self.width - text_width) // 2
                draw.text((x, title_y), line, fill=self.text_color, font=self.title_font)
                title_y += self.title_font.size + 10
            
            title_y += 60  # Space after title
        
        # Bullets in top half (centered) with proper wrapping alignment
        if bullets:
            current_y = title_y
            
            for bullet in bullets:
                # Parse <highlight> tags in bullet
                import re
                m = re.search(r'<highlight>(.+?)</highlight>', bullet)
                if m:
                    highlight_word = m.group(1)
                    clean_bullet = re.sub(r'<highlight>(.+?)</highlight>', highlight_word, bullet)
                else:
                    highlight_word = None
                    clean_bullet = bullet
                
                # Wrap the bullet content (without the bullet point)
                bullet_lines = self._wrap_text(clean_bullet, self.body_font, self.safe_width - 20, draw)
                
                # Draw bullet point and content
                bullet_point = "• "
                bullet_point_width = draw.textbbox((0, 0), bullet_point, font=self.body_font)[2]
                
                for i, line in enumerate(bullet_lines):
                    if i == 0:
                        # First line: draw bullet point + content (centered)
                        full_line = bullet_point + line
                        bbox = draw.textbbox((0, 0), full_line, font=self.body_font)
                        text_width = bbox[2] - bbox[0]
                        x = (self.width - text_width) // 2
                        
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = full_line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x, current_y), full_line, fill=self.text_color, font=self.body_font)
                    else:
                        # Wrapped lines: align with text content (not bullet point) and center
                        x_aligned = (self.width - bullet_point_width) // 2 + bullet_point_width
                        bbox = draw.textbbox((0, 0), line, font=self.body_font)
                        line_width = bbox[2] - bbox[0]
                        x = (self.width - line_width) // 2
                        
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x + w_pre
                            rect_y = current_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x, current_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre, current_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre + w_word, current_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x, current_y), line, fill=self.text_color, font=self.body_font)
                    
                    current_y += self.body_font.size + 15
                current_y += 10
        
        # Bottom 1/2: image with Ken Burns effect
        if sample_img:
            # Resize and crop image for bottom 1/2
            img_cropped = self._ken_burns_half(sample_img, self.width, top_height, current_time, segment_start_time, segment_duration, slide_number)
            draw._image.paste(img_cropped, (0, top_height))
        
        # Draw purple divider line
        draw.line([(0, top_height), (self.width, top_height)], fill=self.divider_color, width=4)
        
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        return draw._image
    
    def _render_p8_fullscreen_floating(self, draw, title, bullets, sample_img, subtitle, current_time=0, segment_start_time=0, segment_duration=None, slide_number=0):
        """P8 – Top Text (Floating Box), Bottom Image (50/50 split) - Different style"""
        # Top 1/2: white background with floating text box
        top_height = self.height // 2
        
        # Title in top half
        if title:
            title_lines = self._wrap_text(title, self.title_font, self.safe_width, draw)
            title_y = self.safe_padding_top + 50
            
            for line in title_lines:
                x = self.safe_padding_sides
                draw.text((x, title_y), line, fill=self.text_color, font=self.title_font)
                title_y += self.title_font.size + 10
            
            title_y += 60  # Space after title
        
        # Floating text box in top half
        if bullets:
            # Calculate text box size
            max_bullet_width = 0
            total_text_height = 0
            
            for bullet in bullets:
                # Parse <highlight> tags in bullet
                import re
                m = re.search(r'<highlight>(.+?)</highlight>', bullet)
                if m:
                    highlight_word = m.group(1)
                    clean_bullet = re.sub(r'<highlight>(.+?)</highlight>', highlight_word, bullet)
                else:
                    highlight_word = None
                    clean_bullet = bullet
                
                lines = self._wrap_text(clean_bullet, self.body_font, self.safe_width - 100, draw)
                for line in lines:
                    bbox = draw.textbbox((0, 0), line, font=self.body_font)
                    max_bullet_width = max(max_bullet_width, bbox[2] - bbox[0])
                total_text_height += len(lines) * (self.body_font.size + 15)
            
            # Draw floating text box in top half
            box_width = max_bullet_width + 60
            box_height = total_text_height + 40
            box_x = self.safe_padding_sides + 30
            box_y = title_y + 30
            
            box_rect = [box_x, box_y, box_x + box_width, box_y + box_height]
            self._create_rounded_rectangle(draw, box_rect, 15, (240, 240, 240), (200, 200, 200))
            
            # Draw bullets in box with proper wrapping alignment
            text_y = box_y + 20
            for bullet in bullets:
                # Parse <highlight> tags in bullet
                import re
                m = re.search(r'<highlight>(.+?)</highlight>', bullet)
                if m:
                    highlight_word = m.group(1)
                    clean_bullet = re.sub(r'<highlight>(.+?)</highlight>', highlight_word, bullet)
                else:
                    highlight_word = None
                    clean_bullet = bullet
                
                # Wrap the bullet content (without the bullet point)
                bullet_lines = self._wrap_text(clean_bullet, self.body_font, box_width - 40, draw)
                
                # Draw bullet point and content
                bullet_point = "• "
                bullet_point_width = draw.textbbox((0, 0), bullet_point, font=self.body_font)[2]
                
                for i, line in enumerate(bullet_lines):
                    x = box_x + 20
                    
                    if i == 0:
                        # First line: draw bullet point + content
                        full_line = bullet_point + line
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = full_line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x + w_pre
                            rect_y = text_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x, text_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre, text_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x + w_pre + w_word, text_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x, text_y), full_line, fill=self.text_color, font=self.body_font)
                    else:
                        # Wrapped lines: align with text content (not bullet point)
                        x_aligned = x + bullet_point_width
                        if highlight_word and highlight_word in line:
                            # Draw highlighted text with yellow background
                            pre, word, post = line.partition(highlight_word)
                            w_pre = draw.textbbox((0, 0), pre, font=self.body_font)[2]
                            w_word = draw.textbbox((0, 0), word, font=self.body_font)[2]
                            h_word = self.body_font.size + 8
                            rect_x = x_aligned + w_pre
                            rect_y = text_y - 4
                            draw.rounded_rectangle([rect_x, rect_y, rect_x + w_word, rect_y + h_word], radius=8, fill=(255, 215, 0))
                            draw.text((x_aligned, text_y), pre, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre, text_y), word, fill=self.text_color, font=self.body_font)
                            draw.text((x_aligned + w_pre + w_word, text_y), post, fill=self.text_color, font=self.body_font)
                        else:
                            # Draw normal text
                            draw.text((x_aligned, text_y), line, fill=self.text_color, font=self.body_font)
                    
                    text_y += self.body_font.size + 15
                text_y += 10  # Extra space between bullets
        
        # Bottom 1/2: image with Ken Burns effect
        if sample_img:
            # Resize and crop image for bottom 1/2
            img_cropped = self._ken_burns_half(sample_img, self.width, top_height, current_time, segment_start_time, segment_duration, slide_number)
            draw._image.paste(img_cropped, (0, top_height))
        
        # Draw purple divider line
        draw.line([(0, top_height), (self.width, top_height)], fill=self.divider_color, width=4)
        
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        return draw._image
    
    def _render_p9_question(self, draw, question, current_time, segment_start_time, subtitle):
        """P9 – Ask a Question - Full White Background"""
        # Centered bold question
        if question:
            question_lines = self._wrap_text(question, self.title_font, self.safe_width, draw)
            question_y = (self.height - len(question_lines) * (self.title_font.size + 10)) // 2
            
            for line in question_lines:
                bbox = draw.textbbox((0, 0), line, font=self.title_font)
                text_width = bbox[2] - bbox[0]
                x = (self.width - text_width) // 2
                draw.text((x, question_y), line, fill=self.text_color, font=self.title_font)
                question_y += self.title_font.size + 10
        
        # Animated timer bar (optional)
        if current_time > 0:
            # Simple progress bar at bottom
            bar_width = self.safe_width
            bar_height = 8
            bar_x = self.safe_padding_sides
            bar_y = self.height - self.safe_padding_bottom - 50
            
            # Background bar
            draw.rectangle([bar_x, bar_y, bar_x + bar_width, bar_y + bar_height], fill=(200, 200, 200))
            
            # Progress bar
            progress = min(1.0, (current_time - segment_start_time) / 10.0)  # 10 second timer
            progress_width = int(bar_width * progress)
            draw.rectangle([bar_x, bar_y, bar_x + progress_width, bar_y + bar_height], fill=self.accent_color)
        
        if subtitle:
            self._draw_subtitle(draw._image, subtitle)
        return draw._image
    
    def create_portrait_video_clip(self, format_id, data, duration=5.0, background_img=None):
        """
        Create a MoviePy video clip for portrait format
        
        Args:
            format_id (str): Format ID (P1-P9)
            data (dict): Slide data
            duration (float): Clip duration in seconds
            background_img (PIL.Image): Background image
        
        Returns:
            ImageClip: MoviePy video clip
        """
        def make_frame(t):
            # Create frame at time t
            img = self.render_portrait_slide(format_id, data, background_img, t, 0)
            return np.array(img)
        
        return ImageClip(make_frame, duration=duration)
    
    def export_portrait_image(self, format_id, data, output_path, background_img=None):
        """
        Export portrait slide as single image
        
        Args:
            format_id (str): Format ID (P1-P9)
            data (dict): Slide data
            output_path (str): Output file path
            background_img (PIL.Image): Background image
        """
        img = self.render_portrait_slide(format_id, data, background_img)
        img.save(output_path, quality=95)
        print(f"Portrait slide exported to: {output_path}")

# Example usage and testing
if __name__ == "__main__":
    # Test the portrait slide generator
    generator = PortraitSlideGenerator()
    
    # Test data
    test_data = {
        'title': 'Building Effective Teams',
        'bullets': [
            'Clear communication channels',
            'Defined roles and responsibilities', 
            'Regular feedback and recognition',
            'Continuous learning and development'
        ],
        'subtitle': 'Professional Development Series',
        'question': 'What makes a great team leader?'
    }
    
    # Test each format
    formats = ['P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8', 'P9']
    
    for format_id in formats:
        output_path = f"test_portrait_{format_id}.png"
        generator.export_portrait_image(format_id, test_data, output_path)
        print(f"Generated {format_id} format: {output_path}") 