# Metadata Wipe 🔒

A privacy-focused web application that allows users to safely remove metadata from images and documents while preserving quality.

![Metadata Wipe](https://img.shields.io/badge/Python-3.13-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 🌟 Features

- **Easy Upload**: Drag-and-drop or click to upload files
- **Batch Processing**: Upload and clean up to 20 files at once (max 100MB total)
- **Wide Format Support**: Supports Images (JPEG, PNG, WebP, HEIC, TIFF, BMP, GIF) and Documents (PDF)
- **Metadata Extraction**: Automatically detects and displays all embedded metadata including EXIF, IPTC, XMP, and PDF properties
- **Privacy Protection**: Remove sensitive EXIF, GPS, Author, Creator, and other metadata
- **Quality Preservation**: Maintains original image quality during processing (preserves GIF animations)
- **PDF Support**: View and clean PDF metadata
- **File Preview**: Built-in preview for both images and PDFs
- **Auto-Cleanup**: Temporary files automatically deleted after 2 minutes or upon application closure
- **Modern UI**: Beautiful, responsive interface with dark theme
- **Secure**: No logging, no tracking, complete privacy. Files are processed locally.

## 📋 Supported Formats

- **Images**:
  - JPEG / JPG
  - PNG
  - WebP
  - HEIC / HEIF (Converted to JPEG upon cleaning)
  - TIFF / TIF
  - BMP
  - GIF (Animation preserved)
- **Documents**:
  - PDF

Maximum file size: **30MB** per file (100MB total for batch)

## 🚀 Quick Start

### Prerequisites

- Python 3.13 or higher

### Installation & Running

The application comes with easy-to-use scripts for Windows:

1. **Setup**:
   Double-click `setup.bat` to automatically:
   - Create a virtual environment
   - Upgrade pip
   - Install all required dependencies

2. **Run**:
   Double-click `run.bat` to:
   - Start the server
   - Automatically use the virtual environment

3. **Open your browser**:
   The application will be available at: `http://localhost:5000`

### Manual Installation

If you prefer to install manually:

1. **Create and activate a virtual environment**:
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**:
   ```bash
   python app.py
   ```

## 🛠️ Technology Stack

### Backend
- **Flask**: Lightweight web framework
- **Pillow**: Image processing
- **piexif**: EXIF metadata handling
- **ExifRead**: Advanced EXIF/IPTC reading
- **pypdf**: PDF metadata handling
- **pillow-heif**: HEIC support
- **Werkzeug**: File upload utilities

### Frontend
- **HTML5**: Semantic markup
- **CSS3**: Modern styling with animations
- **Vanilla JavaScript**: No framework overhead
- **Google Fonts (Inter)**: Clean typography

## 📊 Metadata Types Detected

### 📷 Camera Information
- Camera make and model
- Lens information
- Aperture (f-stop)
- Shutter speed
- ISO sensitivity

### 📍 Location Data
- GPS coordinates (latitude/longitude)
- Altitude
- Location references

### 📄 Document Info (PDF)
- Title, Subject, Keywords
- Author, Creator, Producer
- Creation and Modification Dates
- Encryption status

### 📅 Date & Time
- Date taken (original)
- Date modified
- Timestamps

### 💻 Software
- Editing software used
- Processing information

### 📋 Other
- Image format
- Dimensions
- Color mode
- XMP Data

## 🔒 Security Features

- **File Validation**: Magic byte verification
- **Size Limits**: 30MB per file / 100MB batch limit
- **Secure Filenames**: UUID-based storage
- **Auto-Cleanup**: 2-minute file retention and cleanup on shutdown
- **No Logging**: Files never logged or stored permanently
- **Input Sanitization**: Protection against malicious uploads

## 📁 Project Structure

```
Metadata Wipe/
├── app.py                 # Flask backend
├── metadata_utils.py      # Core metadata processing logic
├── requirements.txt       # Python dependencies
├── setup.bat              # Setup script (venv + install)
├── run.bat                # Startup script
├── templates/
│   └── index.html        # Main HTML template
├── static/
│   ├── style.css         # Styling
│   └── script.js         # Frontend logic
└── temp_uploads/         # Temporary file storage (auto-created)
```

## 🔧 Configuration

Edit `app.py` to customize:

```python
app.config['MAX_CONTENT_LENGTH'] = 30 * 1024 * 1024  # Max file size
app.config['FILE_CLEANUP_MINUTES'] = 2                # Cleanup interval
app.config['MAX_BATCH_SIZE'] = 20                     # Max files in batch
app.config['MAX_TOTAL_BATCH_SIZE'] = 100 * 1024 * 1024 # Max batch size
```

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- **Pillow**: Python Imaging Library
- **piexif**: EXIF manipulation
- **Flask**: Web framework
- **pypdf**: PDF manipulation
- **Inter Font**: Google Fonts

## 📞 Support

If you encounter any issues or have questions, please open an issue on GitHub.

---

**Made with ❤️ for privacy-conscious users**

🔒 Your privacy is our priority. Files are processed locally and never stored.
