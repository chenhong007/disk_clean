"""
Create icon for LightSpeedCleaner
"""

from PIL import Image, ImageDraw, ImageFont
import os

def create_icon():
    """Create icon files for LightSpeedCleaner"""
    # Ensure icons directory exists
    if not os.path.exists('icons'):
        os.makedirs('icons')
    
    # Create a 512x512 image with transparent background
    img = Image.new('RGBA', (512, 512), color=(0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Draw circular background with gradient-like effect
    # Outer circle - dark blue
    draw.ellipse((0, 0, 512, 512), fill=(25, 118, 210))
    # Inner highlight
    draw.ellipse((20, 20, 492, 300), fill=(33, 150, 243))
    
    # Draw a lightning bolt (representing speed)
    lightning_points = [
        (280, 100),   # Top
        (200, 260),   # Left mid
        (260, 260),   # Inner left
        (180, 420),   # Bottom
        (320, 240),   # Right mid
        (260, 240),   # Inner right
    ]
    draw.polygon(lightning_points, fill=(255, 235, 59))  # Yellow lightning
    
    # Draw broom/brush strokes (representing cleaning)
    for i in range(3):
        y_offset = 340 + i * 25
        draw.rounded_rectangle(
            (100 + i * 20, y_offset, 400 - i * 20, y_offset + 15),
            radius=5,
            fill=(255, 255, 255, 200)
        )
    
    # Save as PNG
    png_path = os.path.join('icons', 'cleaner.png')
    img.save(png_path)
    print(f"Created PNG icon: {os.path.abspath(png_path)}")
    
    # Save as ICO with multiple sizes
    ico_path = os.path.join('icons', 'cleaner.ico')
    img.save(ico_path, format='ICO', sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(f"Created ICO icon: {os.path.abspath(ico_path)}")

if __name__ == '__main__':
    create_icon()

