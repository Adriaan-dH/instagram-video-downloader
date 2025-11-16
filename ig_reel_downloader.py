import os
import threading
import queue
import subprocess
from urllib.parse import urlparse
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from io import BytesIO

import requests
import instaloader
from PIL import Image, ImageTk

# URL Processing Utilities
def extract_shortcode_from_url(url: str) -> str | None:
    """
    Extracts the Instagram shortcode from various URL formats.
    
    Handles common Instagram URL patterns:
    - https://www.instagram.com/reel/SHORTCODE/
    - https://instagram.com/p/SHORTCODE/
    - Direct shortcode input
    
    Returns the shortcode if found, otherwise returns None.
    """
    if not url:
        return None
        
    try:
        parsed_url = urlparse(url)
        path_segments = [segment for segment in parsed_url.path.split('/') if segment]
        
        # Handle /reel/SHORTCODE/, /p/SHORTCODE/, /tv/SHORTCODE/ patterns
        if len(path_segments) >= 2 and path_segments[0] in ('reel', 'p', 'tv'):
            return path_segments[1]
            
        # Handle direct shortcode input
        if len(path_segments) == 1 and len(path_segments[0]) >= 6:
            return path_segments[0]
            
    except Exception:
        return None
        
    return None

#  Main Application Class
class ReelDownloaderApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        # Configure main window
        self.title("Instagram Reel Downloader")
        self.geometry("750x500")
        self.resizable(False, False)
        self.configure(bg='#f5f5f5')
        
        # Application state variables
        self.instaloader_instance = instaloader.Instaloader(download_videos=True)
        self.current_post_data = None
        self.thumbnail_image = None
        self.thread_queue = queue.Queue()
        self.default_download_folder = os.getcwd()
        
        self.initialise_ui()
        self.start_queue_processor()

    def initialise_ui(self):
        """Sets up all GUI components with improved spacing and visual design."""
        main_padding = 12
        
        self.style = ttk.Style()
        self.style.configure('TFrame', background='#f5f5f5')
        self.style.configure('TLabel', background='#f5f5f5', font=('Segoe UI', 9))
        self.style.configure('TLabelframe', background='#f5f5f5', font=('Segoe UI', 9, 'bold'))
        self.style.configure('TLabelframe.Label', background='#f5f5f5')
        self.style.configure('TButton', font=('Segoe UI', 9))
        self.style.configure('TProgressbar', background='#4CAF50')
        
        # URL input section
        url_frame = ttk.Frame(self)
        url_frame.pack(fill='x', padx=main_padding, pady=(main_padding, 8))
        
        ttk.Label(url_frame, text="Instagram Reel URL:", font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        
        url_input_frame = ttk.Frame(url_frame)
        url_input_frame.pack(fill='x', pady=(6, 0))
        
        self.url_entry = ttk.Entry(url_input_frame, font=('Segoe UI', 10))
        self.url_entry.pack(side='left', fill='x', expand=True, ipady=4)
        
        self.check_button = ttk.Button(url_input_frame, text="Check Availability", command=self.check_url, width=15)
        self.check_button.pack(side='left', padx=(8, 0))

        # Status display section
        status_frame = ttk.Frame(self)
        status_frame.pack(fill='x', padx=main_padding, pady=(0, 8))
        
        self.status_label = ttk.Label(status_frame, text="Ready to check URL", foreground="#666666", font=('Segoe UI', 9, 'bold'))
        self.status_label.pack(side='left')
        
        self.owner_label = ttk.Label(status_frame, text="", foreground="#2196F3", font=('Segoe UI', 9))
        self.owner_label.pack(side='left', padx=(15, 0))

        # Main content area
        content_frame = ttk.Frame(self)
        content_frame.pack(fill='both', padx=main_padding, pady=(0, 8), expand=True)

        # Thumbnail preview panel
        preview_frame = ttk.LabelFrame(content_frame, text="Video Preview")
        preview_frame.pack(side='left', fill='both', padx=(0, 12))
        
        self.thumbnail_canvas = tk.Canvas(preview_frame, width=100, height=200, bg='#e9e9e9', highlightthickness=1, highlightbackground='#cccccc')
        self.thumbnail_canvas.pack(padx=10, pady=10)
        self.thumbnail_canvas.create_text(50, 100, text="Preview", fill='#999999', font=('Segoe UI', 10))

        # Controls panel
        controls_frame = ttk.Frame(content_frame)
        controls_frame.pack(side='left', fill='both', expand=True)

        # Download location section
        location_frame = ttk.LabelFrame(controls_frame, text="Download Location")
        location_frame.pack(fill='x', pady=(0, 12))
        
        ttk.Label(location_frame, text="Save to folder:").pack(anchor='w', pady=(8, 4))
        
        folder_selection_frame = ttk.Frame(location_frame)
        folder_selection_frame.pack(fill='x', padx=8, pady=(0, 8))
        
        self.folder_entry = ttk.Entry(folder_selection_frame, font=('Segoe UI', 9))
        self.folder_entry.insert(0, self.default_download_folder)
        self.folder_entry.pack(side='left', fill='x', expand=True, ipady=3)
        
        ttk.Button(folder_selection_frame, text="Browse", command=self.select_download_folder).pack(side='left', padx=(6, 0))

        # Download action section
        action_frame = ttk.Frame(controls_frame)
        action_frame.pack(fill='x', pady=(8, 0))
        
        self.download_button = ttk.Button(action_frame, text="Download Reel as MP4", command=self.start_download, state='disabled', style='Accent.TButton')
        self.download_button.pack(fill='x', pady=(0, 12))

        # Progress tracking section
        progress_frame = ttk.Frame(controls_frame)
        progress_frame.pack(fill='x')
        
        self.progress_bar = ttk.Progressbar(progress_frame, orient='horizontal', mode='determinate', length=100)
        self.progress_bar.pack(fill='x', pady=(0, 6))
        
        self.progress_label = ttk.Label(progress_frame, text="Waiting for action...", foreground="#555555")
        self.progress_label.pack(anchor='w')

        # Log output section
        log_frame = ttk.LabelFrame(self, text="Activity Log")
        log_frame.pack(fill='both', padx=main_padding, pady=(0, main_padding), expand=True)
        
        self.log_text = tk.Text(log_frame, height=6, state='disabled', wrap='word', font=('Consolas', 9), bg='#fafafa', fg='#333333', relief='flat', padx=10, pady=10)
        
        log_scrollbar = ttk.Scrollbar(log_frame, orient='vertical', command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        
        self.log_text.pack(side='left', fill='both', expand=True)
        log_scrollbar.pack(side='right', fill='y')

    def add_log_message(self, message: str):
        """Appends a message to the activity log with timestamp."""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.log_text.configure(state='normal')
        self.log_text.insert('end', f"[{timestamp}] {message}\n")
        self.log_text.see('end')
        self.log_text.configure(state='disabled')

    def update_status(self, text: str, color: str = "#666666"):
        """Updates the status label with new text and color."""
        self.status_label.config(text=text, foreground=color)

    def update_owner_info(self, text: str):
        """Updates the content owner information display."""
        self.owner_label.config(text=text)

    def select_download_folder(self):
        """Opens a dialog to select the download destination folder."""
        selected_folder = filedialog.askdirectory(initialdir=self.folder_entry.get() or self.default_download_folder)
        if selected_folder:
            self.folder_entry.delete(0, 'end')
            self.folder_entry.insert(0, selected_folder)

    def check_url(self):
        """Initiates the process to validate the Instagram URL and fetch metadata."""
        url = self.url_entry.get().strip()
        shortcode = extract_shortcode_from_url(url)
        
        if not shortcode:
            messagebox.showerror("Invalid URL", "Please enter a valid Instagram Reel URL or shortcode.")
            self.update_status("Invalid URL format", "#F44336")
            self.download_button.config(state='disabled')
            return
            
        self.update_status("Checking URL...", "#FF9800")
        self.add_log_message(f"Checking URL: {url}")
        self.download_button.config(state='disabled')
        
        threading.Thread(target=self.fetch_post_metadata, args=(shortcode,), daemon=True).start()

    def fetch_post_metadata(self, shortcode):
        """
        Fetches Instagram post metadata in a background thread.
        
        Uses Instaloader to retrieve post information without authentication
        for publicly available content.
        """
        try:
            post = instaloader.Post.from_shortcode(self.instaloader_instance.context, shortcode)
            
            # Compile relevant post data
            self.current_post_data = {
                'shortcode': shortcode,
                'owner_username': post.owner_username,
                'is_video': post.is_video,
                'video_url': getattr(post, 'video_url', None),
                'thumbnail_url': getattr(post, 'url', None),
            }
            
            self.thread_queue.put(('metadata_success', None))
            
        except instaloader.exceptions.QueryReturnedNotFoundException:
            self.current_post_data = None
            self.thread_queue.put(('metadata_not_found', None))
        except Exception as error:
            self.current_post_data = None
            self.thread_queue.put(('metadata_error', str(error)))

    def start_queue_processor(self):
        """
        Processes messages from the background thread queue.
        
        This method runs periodically to update the UI based on
        background thread completion status.
        """
        def process_queue():
            try:
                while True:
                    message_type, data = self.thread_queue.get_nowait()
                    
                    if message_type == 'metadata_success':
                        self.handle_metadata_success()
                    elif message_type == 'metadata_not_found':
                        self.update_status("Content not found", "#F44336")
                        self.add_log_message("Post not found or inaccessible (may be private or deleted)")
                        self.clear_thumbnail()
                        self.download_button.config(state='disabled')
                    elif message_type == 'metadata_error':
                        self.update_status("Connection error", "#F44336")
                        self.add_log_message(f"Error checking post: {data}")
                        self.clear_thumbnail()
                        self.download_button.config(state='disabled')
                    elif message_type == 'download_progress':
                        self.update_download_progress(data)
                    elif message_type == 'download_complete':
                        file_path = data
                        self.add_log_message(f"Download completed: {file_path}")
                        self.progress_label.config(text="Download finished")
                        self.download_button.config(state='normal')
                        self.progress_bar['value'] = 0
                    elif message_type == 'download_error':
                        self.add_log_message(f"Download failed: {data}")
                        messagebox.showerror("Download Error", str(data))
                        self.progress_label.config(text="Download failed")
                        self.download_button.config(state='normal')
                        self.progress_bar['value'] = 0
                        
            except queue.Empty:
                pass
            finally:
                self.after(200, process_queue)
                
        process_queue()

    def handle_metadata_success(self):
        """Processes successfully retrieved post metadata and updates UI accordingly."""
        post = self.current_post_data
        if not post:
            self.update_status("Unknown error", "#F44336")
            return
            
        if not post.get('is_video') or not post.get('video_url'):
            self.update_status("Not a video reel", "#F44336")
            self.add_log_message("The provided URL does not point to a video reel.")
            self.clear_thumbnail()
            self.download_button.config(state='disabled')
            return
            
        self.update_status("Reel available for download", "#4CAF50")
        self.update_owner_info(f"Creator: @{post['owner_username']}")
        self.add_log_message(f"Found video reel by @{post['owner_username']}")
        self.download_button.config(state='normal')
        
        threading.Thread(target=self.load_thumbnail_image, args=(post['thumbnail_url'],), daemon=True).start()

    def clear_thumbnail(self):
        """Clears the thumbnail preview area."""
        self.thumbnail_canvas.delete('all')
        self.thumbnail_image = None
        self.thumbnail_canvas.create_text(50, 100, text="Unavailable", fill='#999999', font=('Segoe UI', 10))

    def load_thumbnail_image(self, image_url):
        """
        Downloads and displays the reel thumbnail image.
        Runs in a background thread to avoid blocking the UI.
        """
        if not image_url:
            return
            
        try:
            response = requests.get(image_url, timeout=10)
            response.raise_for_status()
            
            image = Image.open(BytesIO(response.content))
            image.thumbnail((100, 200))
            self.thumbnail_image = ImageTk.PhotoImage(image)
            
            def display_thumbnail():
                self.thumbnail_canvas.delete('all')
                self.thumbnail_canvas.create_image(50, 100, image=self.thumbnail_image)
                
            self.after(0, display_thumbnail)
            
        except Exception as error:
            self.add_log_message(f"Could not load thumbnail: {error}")

    def start_download(self):
        """Initiates the download process for the Instagram reel."""
        post = self.current_post_data
        if not post:
            messagebox.showerror("No Post Data", "Please check the URL first.")
            return
            
        download_folder = self.folder_entry.get() or self.default_download_folder
        if not os.path.isdir(download_folder):
            messagebox.showerror("Invalid Folder", "Please select a valid download folder.")
            return

        # Generate filename: username_shortcode.mp4
        filename = f"{post['owner_username']}_{post['shortcode']}.mp4"
        save_path = os.path.join(download_folder, filename)
        
        self.download_button.config(state='disabled')
        self.progress_bar['value'] = 0
        self.progress_label.config(text="Starting download...")
        self.add_log_message(f"Beginning download: {save_path}")

        threading.Thread(target=self.download_video_file, 
                        args=(post['video_url'], save_path), daemon=True).start()

    def download_video_file(self, video_url, output_path):
        """
        Downloads the video file from Instagram's servers.
        Implements streaming download with progress tracking and
        saves directly as MP4 format.
        """
        try:
            with requests.get(video_url, stream=True, timeout=15) as response:
                response.raise_for_status()
                
                total_size = int(response.headers.get('content-length', 0))
                chunk_size = 32 * 1024  # 32KB chunks
                downloaded_size = 0
                
                temporary_path = output_path + ".part"
                
                with open(temporary_path, 'wb') as file:
                    for chunk in response.iter_content(chunk_size=chunk_size):
                        if chunk:
                            file.write(chunk)
                            downloaded_size += len(chunk)
                            
                            # Calculate and report progress
                            if total_size > 0:
                                progress = int((downloaded_size / total_size) * 100)
                                self.thread_queue.put(('download_progress', progress))
                
                # Rename from temporary to final filename
                os.rename(temporary_path, output_path)
                
                self.thread_queue.put(('download_complete', output_path))
                
        except Exception as error:
            self.thread_queue.put(('download_error', str(error)))

    def update_download_progress(self, percentage):
        """Updates the progress bar and label during download."""
        self.progress_bar['value'] = percentage
        self.progress_label.config(text=f"Downloading... {percentage}%")

def main():
    application = ReelDownloaderApp()
    application.mainloop()

if __name__ == "__main__":
    main()