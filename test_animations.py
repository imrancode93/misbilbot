#!/usr/bin/env python3
"""
Simple script to test animations in the animations folder.
Displays each animation for 5 seconds.
"""

import sys
import os
import time
import tkinter as tk
from pathlib import Path
from PIL import Image, ImageTk

# Set DISPLAY environment variable for Raspberry Pi
if 'DISPLAY' not in os.environ:
    os.environ['DISPLAY'] = ':0'

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    print("⚠️  opencv-python not installed. Install with: pip install opencv-python")
    sys.exit(1)

ANIMATIONS_PATH = Path(__file__).parent / "animations"

def load_video_frames(video_path):
    """Load all frames from an MP4 video."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        print(f"❌ Failed to open: {video_path}")
        return []
    
    frames = []
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
    print(f"📹 Loading {video_path.name}: {frame_count} frames @ {fps:.1f} fps")
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        
        # Convert BGR to RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        # Resize to fit display (720x720)
        height, width = frame_rgb.shape[:2]
        max_size = 720
        if width > max_size or height > max_size:
            scale = max_size / max(width, height)
            new_width = int(width * scale)
            new_height = int(height * scale)
            frame_rgb = cv2.resize(frame_rgb, (new_width, new_height))
        
        # Convert to PIL Image then to PhotoImage
        pil_image = Image.fromarray(frame_rgb)
        photo = ImageTk.PhotoImage(image=pil_image)
        frames.append(photo)
    
    cap.release()
    print(f"✅ Loaded {len(frames)} frames")
    return frames, fps

def play_animation(root, label, frames, fps, duration=5):
    """Play animation frames."""
    if not frames:
        return
    
    frame_delay = int(1000 / fps)  # milliseconds per frame
    total_frames = int(duration * fps)
    frame_index = 0
    
    def update_frame():
        nonlocal frame_index
        if frame_index < len(frames) and frame_index < total_frames:
            label.configure(image=frames[frame_index])
            label.image = frames[frame_index]  # Keep reference
            frame_index += 1
            root.after(frame_delay, update_frame)
        else:
            label.configure(image="")
            label.image = None
    
    update_frame()

def main():
    """Main test function."""
    # Find all MP4 files
    video_files = list(ANIMATIONS_PATH.glob("*.mp4"))
    
    if not video_files:
        print(f"❌ No MP4 files found in {ANIMATIONS_PATH}")
        return
    
    print(f"🎬 Found {len(video_files)} animation files:")
    for vf in video_files:
        print(f"   - {vf.name}")
    print()
    
    # Create tkinter window
    root = tk.Tk()
    root.title("Animation Test")
    root.configure(bg='black')
    root.geometry("720x720")
    
    # Create label for animation
    label = tk.Label(root, bg='black')
    label.pack(fill=tk.BOTH, expand=True)
    
    # Status label
    status_label = tk.Label(
        root,
        text="",
        font=("Arial", 16),
        bg='black',
        fg='white'
    )
    status_label.pack(pady=10)
    
    current_video_index = 0
    
    def show_next_animation():
        nonlocal current_video_index
        
        if current_video_index >= len(video_files):
            print("\n✅ All animations tested!")
            root.quit()
            return
        
        video_path = video_files[current_video_index]
        status_label.config(text=f"Playing: {video_path.name}")
        print(f"\n▶️  Playing: {video_path.name}")
        
        frames, fps = load_video_frames(video_path)
        
        if frames:
            play_animation(root, label, frames, fps, duration=5)
            # Schedule next animation after 5 seconds
            root.after(5000, show_next_animation)
        else:
            # Skip to next if failed
            root.after(1000, show_next_animation)
        
        current_video_index += 1
    
    # Start with first animation
    show_next_animation()
    
    # Handle window close
    def on_closing():
        print("\n👋 Test stopped by user")
        root.quit()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    
    print("\n🎬 Starting animation test...")
    print("   Each animation will play for 5 seconds")
    print("   Close the window to stop\n")
    
    root.mainloop()

if __name__ == "__main__":
    main()
