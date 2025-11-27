# Metadata Wipe 🔒

A privacy-focused web application that allows users to safely remove metadata from images while preserving image quality.

![Metadata Wipe](https://img.shields.io/badge/Python-3.13-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 🌟 Features

- **Easy Upload**: Drag-and-drop or click to upload images
- **Metadata Extraction**: Automatically detects and displays all embedded metadata
- **Privacy Protection**: Remove sensitive EXIF, GPS, and other metadata
- **Quality Preservation**: Maintains original image quality during processing
- **Auto-Cleanup**: Temporary files automatically deleted after 5 minutes
- **Modern UI**: Beautiful, responsive interface with dark theme
- **Secure**: No logging, no tracking, complete privacy

## 📋 Supported Formats

- JPEG / JPG
- PNG
- WebP

Maximum file size: **30MB**

## 🚀 Quick Start

### Prerequisites

- Python 3.13 or higher
- pip (Python package manager)

### Installation

1. **Clone or navigate to the project directory**
   ```bash
   cd "c:\Users\Harshil\Desktop\Project\Metadata Wipe"
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Open your browser**
   Navigate to: `http://localhost:5000`

## 🛠️ Technology Stack

### Backend
- **Flask 3.0**: Lightweight web framework
- **Pillow 10.1**: Image processing
- **piexif 1.1.3**: EXIF metadata handling
- **Werkzeug 3.0**: File upload utilities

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

## 🔒 Security Features

- **File Validation**: Magic byte verification
- **Size Limits**: 30MB maximum
- **Secure Filenames**: UUID-based storage
- **Auto-Cleanup**: 5-minute file retention
- **No Logging**: Images never logged or stored permanently
- **Input Sanitization**: Protection against malicious uploads

## 📁 Project Structure

```
Metadata Wipe/
├── app.py                 # Flask backend
├── requirements.txt       # Python dependencies
├── templates/
│   └── index.html        # Main HTML template
├── static/
│   ├── style.css         # Styling
│   └── script.js         # Frontend logic
└── temp_uploads/         # Temporary file storage (auto-created)
```

## 🎨 Design Philosophy

- **Privacy First**: No data collection or tracking
- **User-Friendly**: Simple, intuitive interface
- **Modern Aesthetics**: Dark theme with smooth animations
- **Responsive**: Works on desktop and mobile
- **Accessible**: Keyboard navigation and screen reader support

## 🔧 Configuration

Edit `app.py` to customize:

```python
app.config['MAX_CONTENT_LENGTH'] = 30 * 1024 * 1024  # Max file size
app.config['FILE_CLEANUP_MINUTES'] = 5                # Cleanup interval
app.config['ALLOWED_EXTENSIONS'] = {'jpg', 'jpeg', 'png', 'webp'}
```

## 🚀 Deployment

### Local Development
```bash
python app.py
```

### Production (with Gunicorn)
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Docker (Future)
```bash
# Coming soon
```

## 🐛 Troubleshooting

### Issue: "Module not found"
**Solution**: Install dependencies
```bash
pip install -r requirements.txt
```

### Issue: "Port already in use"
**Solution**: Change port in `app.py`
```python
app.run(debug=True, host='0.0.0.0', port=5001)
```

### Issue: "File too large"
**Solution**: Adjust `MAX_CONTENT_LENGTH` in `app.py`

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- **Pillow**: Python Imaging Library
- **piexif**: EXIF manipulation
- **Flask**: Web framework
- **Inter Font**: Google Fonts

## 📞 Support

If you encounter any issues or have questions, please open an issue on GitHub.

## 🔮 Future Enhancements

- [ ] Selective metadata removal (choose specific fields)
- [ ] Batch processing (multiple files)
- [ ] Format conversion
- [ ] PDF metadata removal
- [ ] Video file support
- [ ] Browser extension
- [ ] API access
- [ ] Client-side processing (WebAssembly)

---

**Made with ❤️ for privacy-conscious users**

🔒 Your privacy is our priority. Images are processed locally and never stored.
