"""
UI Display Module - Touchscreen interface using tkinter.
"""

import asyncio
import logging
import sys
import threading
from pathlib import Path
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

try:
    import tkinter as tk
    from tkinter import font
    from PIL import Image, ImageTk
    TKINTER_AVAILABLE = True
except ImportError:
    TKINTER_AVAILABLE = False
    logger.warning("tkinter/PIL not available. UI will not work.")

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    logger.warning("opencv-python not available. Video animations will not work.")

from misbil_bot.modules.base import BaseModule


class UIDisplayModule(BaseModule):
    """UI display module for touchscreen using tkinter."""
    
    def __init__(self, config: dict, event_bus):
        """Initialize UI module.
        
        Config options:
            width: Display width (default: 720)
            height: Display height (default: 720)
            fullscreen: Run in fullscreen (default: True)
            theme: Color theme (default: 'dark')
            animations_path: Path to animations directory (default: 'animations')
        """
        super().__init__(config, event_bus)
        self.width = config.get('width', 720)
        self.height = config.get('height', 720)
        self.fullscreen = config.get('fullscreen', True)
        self.theme = config.get('theme', 'dark')
        self.animations_path = Path(config.get('animations_path', 'animations'))
        
        self.root: Optional[tk.Tk] = None
        self.status_label: Optional[tk.Label] = None
        self.message_label: Optional[tk.Label] = None
        self.animation_label: Optional[tk.Label] = None
        self.current_status = "idle"
        self.current_emotion = "happy"  # Default to happy so blink.mp4 shows, not black.mp4
        self._animation_images = {}
        self._animation_frames = {}  # For GIF frames
        self._animation_index = {}
        self._video_captures = {}  # For MP4 videos (if needed for live playback)
        self._video_frames = {}  # Cached video frames
        self._video_index = {}  # Current frame index for videos
        self._ui_thread = None
        self._update_queue = asyncio.Queue()
        self._wake_word_emotion_played = False
        self._timer_active = False  # Track if timer is running
        self.timer_label: Optional[tk.Label] = None  # Timer overlay label
        # Simple UI mode: use solid colours + emoji instead of video animations.
        # Only for non-AI modes. AI mode uses MP4 animations.
        self.simple_ui = True
        self.simple_ui_for_ai = False  # AI mode uses MP4 animations

        # Mode system (touch UI)
        # home: launcher, clock: full-screen clock, timer: full-screen timer, ai: chatbot visuals
        self.mode: str = "home"
        self._loop = None  # asyncio loop for thread-safe event publishing from tkinter thread
        self._frames: Dict[str, tk.Frame] = {}
        self._clock_job = None

        # Mode widgets
        self.clock_label: Optional[tk.Label] = None
        self.timer_count_label: Optional[tk.Label] = None
        self.home_hint_label: Optional[tk.Label] = None
        self.selected_timer_duration: int = 5  # Default 5 minutes
        self.timer_duration_label: Optional[tk.Label] = None
        
        # Emotion mapping: status -> emotion
        self._emotion_map = {
            'idle': 'happy',
            'listening': 'excited',  # Excited when wake word detected!
            'thinking': 'thoughtful',
            'speaking': 'happy',
            'error': 'sad'
        }
    
    async def initialize(self):
        """Initialize UI."""
        if not TKINTER_AVAILABLE:
            logger.warning("tkinter/PIL not available. UI disabled.")
            self.initialized = True
            return
        
        try:
            # Start UI in separate thread (tkinter needs main thread)
            logger.info("Starting UI thread...")
            self._ui_thread = threading.Thread(target=self._run_ui, daemon=False)
            self._ui_thread.start()
            
            # Wait a bit for UI to initialize
            logger.info("Waiting for UI thread to initialize...")
            await asyncio.sleep(0.5)
            
            # Check if UI thread is still alive
            if not self._ui_thread.is_alive():
                logger.error("UI thread died during initialization!")
            else:
                logger.info("UI thread is running")
            
            # Start update processor
            asyncio.create_task(self._process_updates())
            # Store loop for UI thread -> asyncio thread-safe callbacks
            self._loop = asyncio.get_running_loop()
            
            # Subscribe to calendar events
            self.event_bus.subscribe('calendar_event_soon', self._on_calendar_event)
            self.event_bus.subscribe('show_calendar_events', self._on_show_calendar_events)
            
            self.initialized = True
            logger.info("UI module initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize UI: {e}", exc_info=True)
            raise
    
    def _run_ui(self):
        """Run tkinter UI in separate thread."""
        try:
            # Set DISPLAY if not set (for headless/SSH scenarios)
            import os
            if not os.environ.get('DISPLAY'):
                os.environ['DISPLAY'] = ':0'
                logger.info("Set DISPLAY=:0 for tkinter")
            
            logger.info("Creating tkinter root window...")
            self.root = tk.Tk()
            self.root.title("Misbil Bot")
            self.root.geometry(f"{self.width}x{self.height}")
            
            if self.fullscreen:
                self.root.attributes('-fullscreen', True)
                logger.info("Fullscreen mode enabled")
            
            logger.info("Setting up UI widgets...")
            # Setup UI
            self._setup_ui()
            
            # Apply theme
            self._apply_theme()
            
            # Load animations
            logger.info("Loading animations...")
            self._load_animations()
            
            # Start animation loop
            self._update_animation()
            
            # Try to show the window
            logger.info("Attempting to show window...")
            try:
                self.root.update()  # Force window to appear
                logger.info("Window should now be visible")
            except Exception as e:
                logger.warning(f"Could not show window: {e}")
            
            # Handle window close
            self.root.protocol("WM_DELETE_WINDOW", self._on_close)
            
            # Start tkinter main loop
            logger.info("Starting tkinter mainloop (this will block until window closes)...")
            self.root.mainloop()
            logger.info("Tkinter mainloop exited")
            
        except Exception as e:
            logger.error(f"UI thread error: {e}", exc_info=True)
        finally:
            # Clean up
            if self.root:
                try:
                    self.root.quit()
                except:
                    pass
    
    def _on_close(self):
        """Handle window close event."""
        logger.info("UI window closed")
        self.running = False
        if self.root:
            self.root.quit()
    
    def _setup_ui(self):
        """Setup UI widgets with premium styling."""
        # Premium dark theme colors (store as instance vars for later use)
        self.bg_color = '#0a0a0a'  # Deep black background
        self.fg_color = '#ffffff'  # Primary text
        self.fg_secondary = '#b0b0b0'  # Secondary text
        
        # Premium accent colors
        self.accent_blue = '#4A90E2'  # Modern blue
        self.accent_green = '#50C878'  # Emerald green
        self.accent_yellow = '#FFD700'  # Gold
        self.accent_red = '#FF6B6B'  # Coral red
        
        # Button colors
        btn_clock_bg = '#2196F3'  # Bright blue
        btn_timer_bg = '#4CAF50'  # Green
        btn_ai_bg = '#FFC107'  # Amber
        btn_home_bg = '#424242'  # Dark gray
        
        # Use instance vars for consistency
        bg_color = self.bg_color
        fg_color = self.fg_color
        fg_secondary = self.fg_secondary
        accent_blue = self.accent_blue
        accent_green = self.accent_green
        accent_red = self.accent_red
        
        self.root.configure(bg=bg_color)

        # Root container for stacked frames
        container = tk.Frame(self.root, bg=bg_color)
        container.place(relx=0, rely=0, relwidth=1, relheight=1)

        def mk_frame(name: str) -> tk.Frame:
            f = tk.Frame(container, bg=bg_color)
            f.place(relx=0, rely=0, relwidth=1, relheight=1)
            # Initially hide all frames except home
            if name != "home":
                f.lower()
            self._frames[name] = f
            return f

        home = mk_frame("home")
        clock = mk_frame("clock")
        timer = mk_frame("timer")
        ai = mk_frame("ai")

        # Helper function to create premium buttons with better styling
        def create_premium_button(parent, text, bg_color, fg_color, command, width=14, height=2):
            """Create a premium-styled button with enhanced visual appeal."""
            # Create a slightly lighter shade for hover effect
            def lighten_color(color):
                """Lighten hex color by 10%."""
                if color.startswith('#'):
                    rgb = tuple(int(color[i:i+2], 16) for i in (1, 3, 5))
                    rgb = tuple(min(255, int(c * 1.1)) for c in rgb)
                    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"
                return color
            
            hover_color = lighten_color(bg_color)
            
            btn = tk.Button(
                parent,
                text=text,
                font=font.Font(family="Helvetica", size=28, weight="bold"),
                bg=bg_color,
                fg=fg_color,
                command=command,
                width=width,
                height=height,
                bd=2,
                relief=tk.RAISED,
                highlightthickness=0,
                cursor="hand2",
                activebackground=hover_color,
                activeforeground=fg_color,
                padx=10,
                pady=8,
            )
            return btn

        # ---------- Home screen (Premium Design) ----------
        # Logo/Title area (slightly more compact to fit 3 buttons on small screen)
        title_container = tk.Frame(home, bg=bg_color)
        title_container.pack(pady=(30, 35))
        
        title_font = font.Font(family="Helvetica", size=56, weight="bold")
        title_label = tk.Label(
            title_container,
            text="MISBIL",
            font=title_font,
            bg=bg_color,
            fg=accent_blue,
        )
        title_label.pack()
        
        subtitle_font = font.Font(family="Helvetica", size=18)
        subtitle_label = tk.Label(
            title_container,
            text="Your AI Assistant",
            font=subtitle_font,
            bg=bg_color,
            fg=fg_secondary,
        )
        subtitle_label.pack(pady=(10, 0))

        # Premium buttons container with tighter spacing so all three fit
        btn_container = tk.Frame(home, bg=bg_color)
        btn_container.pack(expand=True, pady=20, padx=20)

        btn_clock = create_premium_button(
            btn_container,
            "🕒  Clock",
            btn_clock_bg,
            fg_color,
            lambda: self._on_touch_mode("clock"),
            width=14,
            height=3
        )
        btn_clock.pack(pady=12, padx=20, fill=tk.X)

        btn_timer = create_premium_button(
            btn_container,
            "⏱️  Timer",
            btn_timer_bg,
            fg_color,
            lambda: self._on_touch_mode("timer"),
            width=14,
            height=3
        )
        btn_timer.pack(pady=12, padx=20, fill=tk.X)

        btn_ai = create_premium_button(
            btn_container,
            "🤖  AI Chat",
            btn_ai_bg,
            '#000000',
            lambda: self._on_touch_mode("ai"),
            width=14,
            height=3
        )
        btn_ai.pack(pady=12, padx=20, fill=tk.X)

        # Hint text
        hint_font = font.Font(family="Helvetica", size=14)
        self.home_hint_label = tk.Label(
            home,
            text="💡 Tip: Say 'Hey Misbil' to enter AI mode",
            font=hint_font,
            bg=bg_color,
            fg=fg_secondary,
        )
        self.home_hint_label.pack(pady=(10, 20))

        # ---------- Clock mode (Premium Design) ----------
        clock_container = tk.Frame(clock, bg=bg_color)
        clock_container.pack(expand=True)
        
        # Date label (above clock)
        date_font = font.Font(family="Helvetica", size=22)
        self.clock_date_label = tk.Label(
            clock_container,
            text="",
            font=date_font,
            bg=bg_color,
            fg=fg_secondary,
        )
        self.clock_date_label.pack(pady=(50, 15))
        
        # Main clock display
        self.clock_label = tk.Label(
            clock_container,
            text="--:--",
            font=font.Font(family="Helvetica", size=130, weight="bold"),
            bg=bg_color,
            fg=accent_blue,
        )
        self.clock_label.pack(expand=True)
        
        # Seconds display (smaller)
        seconds_font = font.Font(family="Helvetica", size=40)
        self.clock_seconds_label = tk.Label(
            clock_container,
            text="",
            font=seconds_font,
            bg=bg_color,
            fg=fg_secondary,
        )
        self.clock_seconds_label.pack(pady=(0, 50))
        
        # Home button
        btn_home_clock = create_premium_button(
            clock,
            "🏠 Home",
            btn_home_bg,
            fg_color,
            lambda: self._on_touch_mode("home"),
            width=12,
            height=2
        )
        btn_home_clock.pack(pady=25)

        # ---------- Timer mode (Premium Design) ----------
        timer_container = tk.Frame(timer, bg=bg_color)
        timer_container.pack(expand=True, fill=tk.BOTH)
        
        # Selected duration display (above timer)
        duration_font = font.Font(family="Helvetica", size=24)
        self.timer_duration_label = tk.Label(
            timer_container,
            text="Duration: 5 min",
            font=duration_font,
            bg=bg_color,
            fg=fg_secondary,
        )
        self.timer_duration_label.pack(pady=(20, 10))
        
        # Timer label
        self.timer_count_label = tk.Label(
            timer_container,
            text="⏱️ 00:00",
            font=font.Font(family="Helvetica", size=110, weight="bold"),
            bg=bg_color,
            fg=accent_green,
        )
        self.timer_count_label.pack(expand=True, pady=20)

        # Duration selection buttons (common durations)
        duration_container = tk.Frame(timer, bg=bg_color)
        duration_container.pack(pady=10)
        
        duration_btn_font = font.Font(family="Helvetica", size=18, weight="bold")
        durations = [1, 5, 10, 15, 30]
        for duration in durations:
            btn = tk.Button(
                duration_container,
                text=f"{duration}min",
                font=duration_btn_font,
                bg=btn_home_bg if duration != 5 else accent_blue,
                fg=fg_color,
                command=lambda d=duration: self._on_touch_select_duration(d),
                width=6,
                height=1,
                bd=1,
                relief=tk.RAISED,
                cursor="hand2",
            )
            btn.pack(side=tk.LEFT, padx=5)

        # Control buttons row
        timer_btn_row = tk.Frame(timer, bg=bg_color)
        timer_btn_row.pack(pady=15)

        # Start button (uses selected duration)
        self.btn_start_timer = create_premium_button(
            timer_btn_row,
            "▶️ Start",
            accent_green,
            fg_color,
            self._on_touch_start_timer,
            width=10,
            height=2,
        )
        self.btn_start_timer.pack(side=tk.LEFT, padx=10)

        btn_stop = create_premium_button(
            timer_btn_row,
            "🛑 Stop",
            accent_red,
            fg_color,
            self._on_touch_stop_timer,
            width=10,
            height=2,
        )
        btn_stop.pack(side=tk.LEFT, padx=10)

        btn_home_timer = create_premium_button(
            timer_btn_row,
            "🏠 Home",
            btn_home_bg,
            fg_color,
            lambda: self._on_touch_mode("home"),
            width=10,
            height=2,
        )
        btn_home_timer.pack(side=tk.LEFT, padx=10)

        # ---------- AI mode (Premium Design) ----------
        ai_container = tk.Frame(ai, bg=bg_color)
        ai_container.pack(fill=tk.BOTH, expand=True)
        
        self.animation_label = tk.Label(
            ai_container,
            bg=bg_color,
            width=self.width,
            height=self.height
        )
        self.animation_label.pack(fill=tk.BOTH, expand=True)

        # Timer overlay for AI mode
        timer_font = font.Font(family="Helvetica", size=85, weight="bold")
        self.timer_label = tk.Label(
            ai_container,
            text="",
            font=timer_font,
            bg=bg_color,
            fg=accent_green,
            anchor=tk.CENTER
        )
        self.timer_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        # Status label (premium styling)
        status_font = font.Font(family="Helvetica", size=30, weight="bold")
        self.status_label = tk.Label(
            ai_container,
            text="Ready",
            font=status_font,
            bg=bg_color,
            fg=accent_blue,
            anchor=tk.CENTER
        )
        self.status_label.pack(pady=18)

        # Message label (premium styling)
        message_font = font.Font(family="Helvetica", size=20)
        self.message_label = tk.Label(
            ai_container,
            text="Say 'Hey Misbil' to start",
            font=message_font,
            bg=bg_color,
            fg=fg_secondary,
            anchor=tk.CENTER,
            wraplength=self.width - 40
        )
        self.message_label.pack(pady=12)
        
        # Home button for AI mode (bottom)
        btn_home_ai = create_premium_button(
            ai_container,
            "🏠 Home",
            btn_home_bg,
            fg_color,
            lambda: self._on_touch_mode("home"),
            width=10,
            height=2,
        )
        btn_home_ai.pack(pady=18)

        # Small home icon in the top-right corner (always visible)
        tk.Button(
            ai_container,
            text="🏠",
            font=font.Font(family="Helvetica", size=20, weight="bold"),
            bg=btn_home_bg,
            fg=fg_color,
            bd=0,
            relief=tk.FLAT,
            highlightthickness=0,
            cursor="hand2",
            command=lambda: self._on_touch_mode("home"),
        ).place(relx=0.92, rely=0.08, anchor=tk.CENTER)

        # Default to home screen
        self._set_mode_sync("home")

    def _on_touch_mode(self, mode: str):
        """Handle touch mode selection from UI thread."""
        self._set_mode_sync(mode)
        if self._loop:
            # Tell controller (thread-safe)
            self._loop.call_soon_threadsafe(self.event_bus.publish, "ui_mode_selected", {"mode": mode})

    def _on_touch_stop_timer(self):
        """Touch stop timer button."""
        if self._loop:
            self._loop.call_soon_threadsafe(self.event_bus.publish, "ui_stop_timer", {})

    def _on_touch_select_duration(self, minutes: int):
        """Select timer duration."""
        self.selected_timer_duration = minutes
        if self.timer_duration_label:
            self.timer_duration_label.config(text=f"Duration: {minutes} min")
        # Update button colors to show selection
        if self.root:
            # Find all duration buttons and update their colors
            btn_home_bg_color = '#424242'  # Dark gray
            for widget in self.root.winfo_children():
                if isinstance(widget, tk.Frame):
                    for child in widget.winfo_children():
                        if isinstance(child, tk.Frame):
                            for btn in child.winfo_children():
                                if isinstance(btn, tk.Button) and "min" in btn.cget("text"):
                                    btn_text = btn.cget("text")
                                    if btn_text == f"{minutes}min":
                                        btn.config(bg=self.accent_blue)
                                    else:
                                        btn.config(bg=btn_home_bg_color)
        logger.info(f"⏱️ Selected timer duration: {minutes} minutes")
    
    def _on_touch_start_timer(self):
        """Touch start button - start timer with selected duration."""
        duration = self.selected_timer_duration
        if self._loop:
            # Reuse the existing intent path so timer plugin handles it
            intent_payload: Dict[str, Any] = {
                "intent": {
                    "name": "set_timer",
                    "params": {"duration": str(duration), "unit": "minutes"},
                    "method": "ui",
                    "original_text": f"start {duration} minute timer from touch UI",
                }
            }
            self._loop.call_soon_threadsafe(self.event_bus.publish, "intent_detected", intent_payload)
            logger.info(f"⏱️ Starting timer for {duration} minutes")
    
    def _on_touch_start_timer_default(self):
        """Touch start button - start a default 5-minute timer (legacy)."""
        self._on_touch_start_timer()

    def _set_mode_sync(self, mode: str):
        """Switch visible frame (UI thread)."""
        logger.info(f"🖥️ Switching UI mode to: {mode}")
        self.mode = mode
        
        # Hide all frames first
        for frame_name, frame in self._frames.items():
            frame.lower()
        
        # Show the selected frame
        frame = self._frames.get(mode)
        if frame:
            frame.lift()
            frame.tkraise()  # Bring to top
            frame.update()  # Force update to ensure visibility
            logger.info(f"✅ Frame '{mode}' lifted and made visible")
        else:
            logger.error(f"❌ Frame '{mode}' not found in {list(self._frames.keys())}")
        
        if mode == "clock":
            self._start_clock_loop()
        else:
            self._stop_clock_loop()
        
        # When switching to AI mode, initialize with idle state so animations show
        if mode == "ai":
            # Set initial idle state so animations start playing
            self.current_status = "idle"
            self.current_emotion = "happy"
            # Update status and message labels to be visible
            if self.status_label:
                self.status_label.config(text="Ready", fg=self.accent_blue, bg=self.bg_color)
            if self.message_label:
                self.message_label.config(text="Say 'Hey Misbil' to start", fg=self.fg_secondary, bg=self.bg_color)
            # Ensure animation label is visible and start animation loop
            if self.animation_label:
                self.animation_label.config(bg=self.bg_color)
                # Force immediate update to show something
                self._update_animation()
                logger.info("✅ AI mode initialized - animation loop started")
        
        # When switching to timer mode, ensure timer label is visible
        if mode == "timer" and self.timer_count_label:
            self.timer_count_label.config(text="⏱️ 00:00", fg=self.accent_green, bg=self.bg_color)
            logger.info("✅ Timer mode initialized - timer label ready")

    def _start_clock_loop(self):
        if not self.root or not self.clock_label:
            return
        if self._clock_job is not None:
            return

        def tick():
            if self.mode != "clock" or not self.root or not self.clock_label:
                self._clock_job = None
                return
            from datetime import datetime
            now = datetime.now()
            # Update main time
            self.clock_label.config(text=now.strftime("%I:%M %p").lstrip("0"))
            # Update date
            if hasattr(self, 'clock_date_label') and self.clock_date_label:
                self.clock_date_label.config(text=now.strftime("%A, %B %d, %Y"))
            # Update seconds
            if hasattr(self, 'clock_seconds_label') and self.clock_seconds_label:
                self.clock_seconds_label.config(text=now.strftime(":%S"))
            self._clock_job = self.root.after(1000, tick)

        tick()

    def _stop_clock_loop(self):
        if self.root and self._clock_job is not None:
            try:
                self.root.after_cancel(self._clock_job)
            except Exception:
                pass
            self._clock_job = None
    
    def _apply_theme(self):
        """Apply color theme."""
        if self.theme == 'dark':
            bg_color = '#1e1e1e'
            fg_color = '#ffffff'
        else:
            bg_color = '#ffffff'
            fg_color = '#000000'
        
        if self.root:
            self.root.configure(bg=bg_color)
            if self.status_label:
                self.status_label.configure(bg=bg_color, fg=fg_color)
            if self.message_label:
                self.message_label.configure(bg=bg_color, fg=fg_color)
            if self.animation_label:
                self.animation_label.configure(bg=bg_color)
    
    def _load_animations(self):
        """Load GIF animations and MP4 videos for different states and emotions."""
        # Video file mapping to emotions/states
        video_mapping = {
            'yellow.mp4': ('emotion_excited', 'listening'),  # Excited/happy - for wake word
            'speaking.mp4': ('speaking',),  # Speaking state
            'blink.mp4': ('idle', 'emotion_happy'),  # Idle/happy - blinking (default idle)
            'red.mp4': ('error', 'emotion_sad'),  # Error/sad
            'black.mp4': ('emotion_neutral',),  # Neutral emotion only (not idle state)
        }
        
        # Load MP4 videos first (priority)
        if CV2_AVAILABLE:
            for video_file, states in video_mapping.items():
                video_path = self.animations_path / video_file
                if video_path.exists():
                    try:
                        # Load video and extract frames
                        cap = cv2.VideoCapture(str(video_path))
                        if not cap.isOpened():
                            logger.warning(f"Failed to open video: {video_path}")
                            continue
                        
                        frames = []
                        fps = cap.get(cv2.CAP_PROP_FPS) or 30
                        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                        
                        logger.info(f"Loading video {video_file} ({frame_count} frames, {fps} fps)")
                        
                        while True:
                            ret, frame = cap.read()
                            if not ret:
                                break
                            
                            # Convert BGR to RGB
                            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                            # Resize to fit display
                            height, width = frame_rgb.shape[:2]
                            max_size = min(self.width, self.height)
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
                        
                        if frames:
                            # Assign to all mapped states
                            for state in states:
                                self._animation_frames[state] = frames
                                self._animation_index[state] = 0
                                self._video_frames[state] = frames
                                self._video_index[state] = 0
                            logger.info(f"Loaded {len(frames)} frames from {video_file} for {states}")
                    except Exception as e:
                        logger.warning(f"Failed to load video {video_path}: {e}")
                else:
                    logger.debug(f"Video not found: {video_path}")
        
        # Load state-based GIF animations (fallback)
        states = ['idle', 'listening', 'thinking', 'speaking', 'error']
        
        for state in states:
            # Skip if already loaded from video
            if state in self._animation_frames:
                continue
                
            gif_path = self.animations_path / f"{state}.gif"
            if gif_path.exists():
                try:
                    # Load GIF frames
                    frames = []
                    img = Image.open(gif_path)
                    try:
                        while True:
                            frames.append(ImageTk.PhotoImage(img.copy()))
                            img.seek(img.tell() + 1)
                    except EOFError:
                        pass
                    
                    if frames:
                        self._animation_frames[state] = frames
                        self._animation_index[state] = 0
                        logger.info(f"Loaded {len(frames)} frames for {state} animation")
                except Exception as e:
                    logger.warning(f"Failed to load animation {gif_path}: {e}")
            else:
                logger.debug(f"Animation not found: {gif_path}")
        
        # Load emotion-based GIF animations (fallback)
        emotions = ['happy', 'excited', 'thoughtful', 'sad', 'neutral', 'wink', 'surprised']
        for emotion in emotions:
            emotion_key = f"emotion_{emotion}"
            # Skip if already loaded from video
            if emotion_key in self._animation_frames:
                continue
                
            gif_path = self.animations_path / f"{emotion_key}.gif"
            if gif_path.exists():
                try:
                    frames = []
                    img = Image.open(gif_path)
                    try:
                        while True:
                            frames.append(ImageTk.PhotoImage(img.copy()))
                            img.seek(img.tell() + 1)
                    except EOFError:
                        pass
                    
                    if frames:
                        self._animation_frames[emotion_key] = frames
                        self._animation_index[emotion_key] = 0
                        logger.info(f"Loaded {len(frames)} frames for {emotion} emotion")
                except Exception as e:
                    logger.warning(f"Failed to load emotion animation {gif_path}: {e}")
    
    def _update_animation(self):
        """Update animation frame with emotion support."""
        if not self.root or not self.animation_label:
            return
        
        # In simple UI mode, animations are handled by status updates instead
        # of playing video frames. But AI mode always uses MP4 animations.
        use_simple_ui = getattr(self, "simple_ui", False) and (self.mode != "ai" or getattr(self, "simple_ui_for_ai", True))
        if use_simple_ui:
            if self.running:
                self.root.after(500, self._update_animation)
            return

        # If a timer is active, we freeze the animation so the timer text
        # drawn into the animation_label stays visible on the small LCD.
        if self._timer_active:
            # Still reschedule so the loop keeps running
            if self.running:
                self.root.after(33, self._update_animation)
            return
        
        # Try state animation first (more specific), then fall back to emotion animation
        state = self.current_status
        emotion_key = f"emotion_{self.current_emotion}"
        
        # Priority: state animation > emotion animation (state is more specific)
        # This ensures "listening" -> yellow.mp4, "speaking" -> speaking.mp4, etc.
        if state in self._animation_frames:
            frames = self._animation_frames[state]
            if frames:
                index = self._animation_index.get(state, 0)
                frame = frames[index]
                self.animation_label.configure(image=frame)
                self.animation_label.image = frame  # Keep reference
                self._animation_index[state] = (index + 1) % len(frames)
        elif emotion_key in self._animation_frames:
            frames = self._animation_frames[emotion_key]
            if frames:
                index = self._animation_index.get(emotion_key, 0)
                frame = frames[index]
                self.animation_label.configure(image=frame)
                self.animation_label.image = frame  # Keep reference
                self._animation_index[emotion_key] = (index + 1) % len(frames)
        else:
            # No animation available - show fallback: big emoji on colored background
            emoji_map = {
                'happy': '😊',
                'excited': '🤩',
                'thoughtful': '🤔',
                'sad': '😟',
                'neutral': '😐',
                'wink': '😉',
                'surprised': '😲'
            }
            bg_map = {
                'idle': self.bg_color,
                'listening': '#FFD700',
                'thinking': self.accent_blue,
                'speaking': self.accent_green,
                'error': self.accent_red,
            }
            emoji = emoji_map.get(self.current_emotion, '😊')
            bg = bg_map.get(state, self.bg_color)
            # Show big emoji on colored background as fallback
            face_font = font.Font(family="Helvetica", size=140, weight="bold")
            self.animation_label.config(
                text=emoji,
                image="",
                bg=bg,
                fg="#FFFFFF",
                font=face_font,
            )
        
        # Schedule next update (30 FPS) - always keep loop running in AI mode
        if self.running:
            self.root.after(33, self._update_animation)
    
    async def _process_updates(self):
        """Process UI updates from async code."""
        logger.info("🔄 UI update processor started")
        processed_count = 0
        while self.running:
            try:
                update = await asyncio.wait_for(self._update_queue.get(), timeout=0.1)
                update_type = update.get('type')
                processed_count += 1
                
                if update_type == 'status':
                    status = update.get('status')
                    emotion = update.get('emotion')
                    self._update_status_sync(status, emotion)
                elif update_type == 'message':
                    message = update.get('message', '')
                    logger.info(f"📨 Processing message #{processed_count}: '{message}' (current mode: {self.mode})")
                    self._update_message_sync(message)
                elif update_type == 'mode':
                    self._set_mode_sync(update.get('mode', 'home'))
                    
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing UI update: {e}", exc_info=True)
    
    def _update_status_sync(self, status: str, emotion: str = None):
        """Update status (called from UI thread).
        
        Args:
            status: Status string
            emotion: Optional emotion override
        """
        if not self.root or not self.status_label:
            return

        # Only apply chat visuals in AI mode
        if self.mode != "ai":
            return
        
        # Use provided emotion or map from status
        if emotion:
            self.current_emotion = emotion
        else:
            emotion = self._emotion_map.get(status, 'neutral')
            self.current_emotion = emotion
        
        self.current_status = status
        
        # Special handling for wake word detection - show excited emotion!
        if status == 'listening' and not self._wake_word_emotion_played:
            self._wake_word_emotion_played = True
            # Try to show a special "wake" or "excited" animation
            if 'emotion_excited' in self._animation_frames or 'emotion_wink' in self._animation_frames:
                # Animation will be handled in _update_animation
                pass
        elif status != 'listening':
            self._wake_word_emotion_played = False
        
        # Simple UI: change background colour + big emoji per state (Premium colors)
        # Only use simple UI if enabled AND not in AI mode (AI mode uses MP4 animations)
        use_simple_ui = getattr(self, "simple_ui", False) and (self.mode != "ai" or getattr(self, "simple_ui_for_ai", True))
        if use_simple_ui and self.animation_label:
            bg_map = {
                'idle': '#0a0a0a',        # Deep black
                'listening': '#FFD700',   # Gold
                'thinking': '#4A90E2',    # Modern blue
                'speaking': '#50C878',    # Emerald green
                'error': '#FF6B6B',       # Coral red
            }
            emoji_map = {
                'idle': '😊',
                'listening': '👂',
                'thinking': '🤔',
                'speaking': '💬',
                'error': '⚠️',
            }
            bg = bg_map.get(status, '#0a0a0a')
            emoji = emoji_map.get(status, '😊')
            # Large font for the emoji face (Premium font)
            face_font = font.Font(family="Helvetica", size=140, weight="bold")
            self.animation_label.config(
                text=emoji,
                image="",
                bg=bg,
                fg="#FFFFFF",
                font=face_font,
            )
        
        # Don't overwrite status label if timer is active (timer text takes priority)
        if not self._timer_active and self.status_label:
            status_texts = {
                'idle': '😊 Ready',
                'listening': '👂 Listening...',
                'thinking': '🤔 Thinking...',
                'speaking': '💬 Speaking...',
                'error': '😟 Error'
            }
            
            text = status_texts.get(status, status)
            self.status_label.config(text=text)
        
        # Trigger emotion animation if available
        if f"emotion_{emotion}" in self._animation_frames:
            # Use emotion animation
            pass  # Will be handled in _update_animation
    
    def _update_message_sync(self, message: str):
        """Update message (called from UI thread)."""
        if not self.root:
            return

        # In timer mode, ALWAYS update the big timer label if it exists
        logger.info(f"_update_message_sync: mode={self.mode}, message='{message}', timer_count_label exists={self.timer_count_label is not None}")
        
        if self.mode == "timer":
            if self.timer_count_label:
                # Format message for timer display
                if message.startswith("⏱️"):
                    display_text = message
                elif "timer" in message.lower() or "minute" in message.lower() or "second" in message.lower():
                    display_text = f"⏱️ {message}"
                else:
                    display_text = f"⏱️ {message}" if not message.startswith("⏱️") else message
                
                # Update the timer label
                try:
                    logger.info(f"⏱️ About to update timer_count_label with: '{display_text}'")
                    self.timer_count_label.config(text=display_text, fg=self.accent_green, bg=self.bg_color)
                    self.timer_count_label.update_idletasks()  # Force immediate update
                    # Also force root update
                    self.root.update_idletasks()
                    logger.info(f"⏱️ Timer mode: Updated timer_count_label to '{display_text}' (mode={self.mode})")
                except Exception as e:
                    logger.error(f"Failed to update timer_count_label: {e}", exc_info=True)
            else:
                logger.error(f"⏱️ Timer mode but timer_count_label is None! Available widgets: {dir(self)}")
            # Always return early in timer mode - don't update message_label
            return
        
        # For non-timer modes, update message_label
        if not self.message_label:
            return
        
        # Normal message text
        self.message_label.config(text=message)

        # For timer messages (start / countdown / finished), show timer text
        # in a big overlay label on top of the animation
        if message.startswith("⏱️"):
            self._timer_active = True  # Mark timer as active - this stops animation updates
            if self.timer_label:
                self.timer_label.config(text=message)
                self.timer_label.lift()  # Bring to front
            elif self.animation_label:
                # Fallback: draw directly on animation label if timer_label doesn't exist
                big_font = font.Font(family="Arial", size=72, weight="bold")
                self.animation_label.config(
                    text=message,
                    font=big_font,
                    image="",  # Stop showing animation frames
                    compound=tk.CENTER,
                )
        elif not message.startswith("⏱️") and self._timer_active:
            # Timer finished or cleared – allow animations again
            self._timer_active = False
            if self.timer_label:
                self.timer_label.config(text="")
            if self.animation_label:
                self.animation_label.config(text="")  # Clear text, animation will resume
    
    async def start(self):
        """Start UI."""
        await super().start()
        logger.info("UI started - entering keep-alive loop")
        # Keep this task running (UI runs in separate thread)
        while self.running:
            await asyncio.sleep(1.0)
        logger.info("UI start() method exiting")
    
    async def update_status(self, status: str, emotion: str = None):
        """Update status (thread-safe).
        
        Args:
            status: Status string (idle, listening, thinking, speaking, error)
            emotion: Optional emotion override (happy, excited, thoughtful, sad, etc.)
        """
        await self._update_queue.put({
            'type': 'status',
            'status': status,
            'emotion': emotion
        })
    
    async def update_message(self, message: str):
        """Update message (thread-safe)."""
        try:
            await self._update_queue.put({'type': 'message', 'message': message})
            logger.debug(f"Queued message update: '{message}'")
        except Exception as e:
            logger.error(f"Failed to queue message update: {e}", exc_info=True)
    
    def update_timer_direct(self, text: str):
        """Direct timer update (thread-safe via root.after)."""
        if self.root and self.timer_count_label:
            def update():
                try:
                    if self.mode == "timer":
                        self.timer_count_label.config(text=text, fg=self.accent_green, bg=self.bg_color)
                        logger.info(f"⏱️ Direct timer update: '{text}'")
                except Exception as e:
                    logger.error(f"Failed direct timer update: {e}")
            self.root.after(0, update)

    async def set_mode(self, mode: str):
        """Set UI mode (thread-safe)."""
        await self._update_queue.put({'type': 'mode', 'mode': mode})
    
    async def _on_calendar_event(self, event_data: dict):
        """Handle calendar event notifications."""
        try:
            event = event_data.get('event', {})
            minutes_until = event_data.get('minutes_until', 0)
            
            summary = event.get('summary', 'Event')
            start = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date')
            
            # Format time
            time_str = ""
            if start:
                try:
                    from datetime import datetime
                    dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                    time_str = dt.strftime('%I:%M %p')
                except:
                    pass
            
            # Format message for LCD
            if minutes_until <= 0:
                message = f"📅 {summary}\nNow!"
            elif minutes_until < 60:
                message = f"📅 {summary}\nIn {int(minutes_until)} min"
                if time_str:
                    message += f" ({time_str})"
            else:
                hours = int(minutes_until / 60)
                message = f"📅 {summary}\nIn {hours}h"
                if time_str:
                    message += f" ({time_str})"
            
            # Display on LCD
            await self.update_status("idle", "excited")
            await self.update_message(message)
            
            logger.info(f"Displaying calendar event on LCD: {summary}")
            
        except Exception as e:
            logger.error(f"Error handling calendar event: {e}")
    
    async def _on_show_calendar_events(self, event_data: dict):
        """Handle request to show calendar events on LCD."""
        try:
            events = event_data.get('events', [])
            
            if not events:
                await self.update_status("idle", "neutral")
                await self.update_message("📅 No upcoming events")
                return
            
            # Format events for LCD display
            from datetime import datetime
            
            if len(events) == 1:
                # Show single event in detail
                event = events[0]
                summary = event.get('summary', 'Event')
                start = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date')
                
                if start:
                    try:
                        dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                        time_str = dt.strftime('%I:%M %p')
                        date_str = dt.strftime('%b %d')
                        message = f"📅 {summary}\n{date_str} at {time_str}"
                    except:
                        message = f"📅 {summary}"
                else:
                    message = f"📅 {summary}"
            else:
                # Show multiple events (first 3)
                message = f"📅 {len(events)} events:\n"
                for i, event in enumerate(events[:3]):
                    summary = event.get('summary', 'Event')
                    start = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date')
                    
                    if start:
                        try:
                            dt = datetime.fromisoformat(start.replace('Z', '+00:00'))
                            time_str = dt.strftime('%I:%M %p')
                            message += f"{i+1}. {summary} {time_str}\n"
                        except:
                            message += f"{i+1}. {summary}\n"
                    else:
                        message += f"{i+1}. {summary}\n"
            
            # Display on LCD
            await self.update_status("idle", "happy")
            await self.update_message(message.strip())
            
            logger.info(f"Displaying {len(events)} calendar events on LCD")
            
        except Exception as e:
            logger.error(f"Error displaying calendar events: {e}")
    
    async def shutdown(self):
        """Shutdown UI."""
        await super().shutdown()
        
        # Stop the running flag so UI thread can exit
        self.running = False
        
        if self.root:
            try:
                # Schedule root destruction in UI thread
                self.root.after(0, self.root.quit)
                # Give it a moment to process
                await asyncio.sleep(0.2)
                # Destroy root window
                if self.root:
                    self.root.destroy()
            except Exception as e:
                logger.warning(f"Error shutting down UI: {e}")
        
        # Wait for UI thread to finish (with timeout)
        if hasattr(self, '_ui_thread') and self._ui_thread.is_alive():
            self._ui_thread.join(timeout=1.0)
        
        logger.info("UI module shut down")
