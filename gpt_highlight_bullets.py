import os
import openai
from dotenv import load_dotenv
import json
import sys

# Usage: python gpt_highlight_bullets.py slides.json
if len(sys.argv) < 2:
    print('Usage: python gpt_highlight_bullets.py slides.json')
    sys.exit(1)

input_path = sys.argv[1]

# Check if file exists
if not os.path.exists(input_path):
    print(f'Error: File {input_path} not found')
    sys.exit(1)

# Load API key from .env
load_dotenv()
openai.api_key = os.getenv('OPENAI_API_KEY')

try:
with open(input_path, 'r', encoding='utf-8') as f:
    slides = json.load(f)
except FileNotFoundError:
    print(f'Error: File {input_path} not found')
    sys.exit(1)
except json.JSONDecodeError as e:
    print(f'Error: Invalid JSON in {input_path}: {e}')
    sys.exit(1)
except Exception as e:
    print(f'Error reading {input_path}: {e}')
    sys.exit(1)

# Safety check: ensure slides is a list
if not isinstance(slides, list):
    print(f'Error: Expected list of slides, got {type(slides)}')
    sys.exit(1)

# Dummy highlight logic for now: highlight the first word in the first bullet of each slide
for slide in slides:
    bullets = slide.get('bullets', [])
    for i, bullet in enumerate(bullets):
        if '<highlight>' not in bullet and i == 0:
            words = bullet.split()
            if len(words) > 1:
                words[1] = f'<highlight>{words[1]}</highlight>'
                bullets[i] = ' '.join(words)
    slide['bullets'] = bullets

try:
with open(input_path, 'w', encoding='utf-8') as f:
    json.dump(slides, f, ensure_ascii=False, indent=2)
        print('[DEBUG] slides.json updated with highlights.')
except Exception as e:
    print(f'Error writing {input_path}: {e}')
    sys.exit(1) 