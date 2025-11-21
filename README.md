# Instagram Reel Downloader

A desktop application for downloading Instagram Reels as MP4 files. This tool provides a simple graphical interface to save Instagram video content without requiring an Instagram account for public content.

## Download

### Windows Executable (Recommended for Windows Users)

[reel_downloader.exe](https://github.com/Adriaan-dH/instagram-video-downloader/releases/download/v1.0/reel_downloader.exe)
- **File size:** 16.6 MB  


Simply download and run the executable file. No installation required.

## System Requirements

- Windows 10 or later
- No additional software dependencies required

## Features

- Download Instagram Reels as MP4 files
- Preview video thumbnails before downloading
- Select custom download locations
- Support for multiple Instagram URL formats
- Download progress tracking
- Activity log for monitoring operations
- No Instagram account required for public content

## Usage Instructions

1. **Launch the application**  
   Double-click `reel_downloader.exe`

2. **Enter Instagram Reel URL**  
   Paste any Instagram Reel URL in the input field  
   Supported formats:  
   - `https://www.instagram.com/reel/SHORTCODE/`  
   - `https://instagram.com/p/SHORTCODE/`  
   - Direct shortcode input

3. **Check Availability**  
   Click "Check Availability" to verify the reel is accessible

4. **Select Download Location**  
   Use the "Browse" button to choose where to save files (or use the default location)

5. **Download**  
   Click "Download Reel as MP4" to start downloading  
   Monitor progress in the progress bar and activity log

### File Naming
Downloaded files are automatically named using the format:  
`username_shortcode.mp4`  
Example: `traveler_ABC123DEF45.mp4`

## Troubleshooting

### Common Issues

**"Content not found" error**  
- The reel may be private, deleted, or the URL is incorrect  
- Ensure the reel is publicly accessible

**Download fails**  
- Check your internet connection  
- Verify the download folder has write permissions

**Application won't start**  
- Ensure you have the latest Windows updates  
- Try running as administrator if permission issues occur

## For Advanced Users

If you prefer to run the Python source code directly:

### Prerequisites
- Python 3.8 or higher
- Required packages: `instaloader`, `requests`, `pillow`, `tkinter`

### Installation & Run
```bash
pip install instaloader requests pillow
python ig_reel_downloader.py
```