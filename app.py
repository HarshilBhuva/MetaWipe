import os
import uuid
import json
import signal
import atexit
import shutil
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, send_file, render_template
from werkzeug.utils import secure_filename
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import piexif
import exifread
import io
import threading
import time

app = Flask(__name__)

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 30 * 1024 * 1024  # 30MB max file size
app.config['UPLOAD_FOLDER'] = 'temp_uploads'
app.config['ALLOWED_EXTENSIONS'] = {'jpg', 'jpeg', 'png', 'webp'}
app.config['FILE_CLEANUP_MINUTES'] = 2

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Store file metadata in memory (for demo - use Redis in production)
file_storage = {}


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def validate_image_file(file_path):
    """Validate that the file is actually an image using magic bytes"""
    try:
        with Image.open(file_path) as img:
            img.verify()
        return True
    except Exception:
        return False


def extract_metadata(image_path):
    """Extract comprehensive metadata from image - ALL types detected"""
    metadata = {
        'camera': {},
        'location': {},
        'datetime': {},
        'software': {},
        'document': {},
        'technical': {},
        'privacy_risk': {},
        'other': {}
    }
    
    try:
        # Method 1: PIL Image basic info
        img = Image.open(image_path)
        
        # Basic image info
        metadata['technical']['format'] = img.format
        metadata['technical']['dimensions'] = f"{img.size[0]} x {img.size[1]} pixels"
        metadata['technical']['color_mode'] = img.mode
        
        # Get DPI/Resolution
        if hasattr(img, 'info') and 'dpi' in img.info:
            metadata['technical']['dpi'] = f"{img.info['dpi'][0]} x {img.info['dpi'][1]}"
        
        # ICC Profile (color management)
        if hasattr(img, 'info') and 'icc_profile' in img.info:
            metadata['technical']['icc_profile'] = f"Present ({len(img.info['icc_profile'])} bytes)"
        
        # PNG specific metadata
        if img.format == 'PNG' and hasattr(img, 'info'):
            for key, value in img.info.items():
                if key not in ['icc_profile', 'dpi'] and isinstance(value, (str, int, float)):
                    metadata['other'][f'png_{key}'] = str(value)
        
        # Method 2: PIL EXIF using TAGS
        exif_data = img.getexif()
        if exif_data:
            for tag_id, value in exif_data.items():
                tag_name = TAGS.get(tag_id, f"Unknown_{tag_id}")
                
                try:
                    # Convert bytes to string
                    if isinstance(value, bytes):
                        value = value.decode('utf-8', errors='ignore').strip('\x00')
                    
                    # Categorize metadata
                    if tag_name in ['Make', 'Model']:
                        metadata['camera'][tag_name.lower()] = value
                    elif tag_name in ['LensModel', 'LensMake', 'LensSpecification']:
                        metadata['camera'][tag_name.lower()] = str(value)
                    elif tag_name in ['FNumber', 'ApertureValue']:
                        if isinstance(value, (int, float)):
                            metadata['camera']['aperture'] = f"f/{value}"
                        elif isinstance(value, tuple) and len(value) == 2:
                            metadata['camera']['aperture'] = f"f/{value[0]/value[1]:.1f}"
                    elif tag_name in ['ExposureTime', 'ShutterSpeedValue']:
                        if isinstance(value, tuple) and len(value) == 2:
                            metadata['camera']['shutter_speed'] = f"{value[0]}/{value[1]}s"
                        else:
                            metadata['camera']['shutter_speed'] = str(value)
                    elif tag_name in ['ISOSpeedRatings', 'ISO']:
                        metadata['camera']['iso'] = str(value)
                    elif tag_name in ['FocalLength', 'FocalLengthIn35mmFilm']:
                        if isinstance(value, tuple) and len(value) == 2:
                            metadata['camera'][tag_name.lower()] = f"{value[0]/value[1]:.1f}mm"
                        else:
                            metadata['camera'][tag_name.lower()] = f"{value}mm"
                    elif tag_name in ['Flash', 'WhiteBalance', 'MeteringMode', 'ExposureMode']:
                        metadata['camera'][tag_name.lower()] = str(value)
                    elif tag_name in ['DateTime', 'DateTimeOriginal', 'DateTimeDigitized']:
                        metadata['datetime'][tag_name.lower()] = value
                    elif tag_name in ['Software', 'ProcessingSoftware', 'HostComputer']:
                        metadata['software'][tag_name.lower()] = value
                    elif tag_name in ['Artist', 'Copyright', 'ImageDescription']:
                        metadata['document'][tag_name.lower()] = value
                        if tag_name in ['Artist', 'Copyright']:
                            metadata['privacy_risk'][f'{tag_name.lower()}_info'] = value
                    elif tag_name in ['UserComment', 'ImageUniqueID', 'CameraSerialNumber']:
                        metadata['privacy_risk'][tag_name.lower()] = str(value)
                    elif tag_name in ['Orientation', 'XResolution', 'YResolution', 'ResolutionUnit']:
                        metadata['technical'][tag_name.lower()] = str(value)
                    elif tag_name == 'GPSInfo':
                        # GPS data handled separately below
                        pass
                    elif tag_name not in ['ExifOffset', 'MakerNote', 'PrintImageMatching']:
                        # Catch-all for other metadata
                        metadata['other'][tag_name] = str(value)[:200]  # Limit length
                
                except Exception as e:
                    print(f"Error processing tag {tag_name}: {e}")
            
            # GPS Information from PIL
            gps_info = exif_data.get_ifd(0x8825)  # GPS IFD
            if gps_info:
                gps_data = {}
                for tag_id, value in gps_info.items():
                    tag_name = GPSTAGS.get(tag_id, f"GPS_{tag_id}")
                    gps_data[tag_name] = value
                
                # Parse GPS coordinates
                if 'GPSLatitude' in gps_data and 'GPSLatitudeRef' in gps_data:
                    lat = gps_data['GPSLatitude']
                    lat_ref = gps_data['GPSLatitudeRef']
                    if isinstance(lat, tuple) and len(lat) == 3:
                        lat_decimal = lat[0] + lat[1]/60 + lat[2]/3600
                        if lat_ref == 'S':
                            lat_decimal = -lat_decimal
                        metadata['location']['latitude'] = f"{lat_decimal:.6f}° {lat_ref}"
                        metadata['privacy_risk']['gps_latitude'] = f"{lat_decimal:.6f}°"
                
                if 'GPSLongitude' in gps_data and 'GPSLongitudeRef' in gps_data:
                    lon = gps_data['GPSLongitude']
                    lon_ref = gps_data['GPSLongitudeRef']
                    if isinstance(lon, tuple) and len(lon) == 3:
                        lon_decimal = lon[0] + lon[1]/60 + lon[2]/3600
                        if lon_ref == 'W':
                            lon_decimal = -lon_decimal
                        metadata['location']['longitude'] = f"{lon_decimal:.6f}° {lon_ref}"
                        metadata['privacy_risk']['gps_longitude'] = f"{lon_decimal:.6f}°"
                
                if 'GPSAltitude' in gps_data:
                    alt = gps_data['GPSAltitude']
                    if isinstance(alt, (int, float)):
                        metadata['location']['altitude'] = f"{alt:.1f}m"
                    elif isinstance(alt, tuple) and len(alt) == 2:
                        metadata['location']['altitude'] = f"{alt[0]/alt[1]:.1f}m"
                
                if 'GPSTimeStamp' in gps_data and 'GPSDateStamp' in gps_data:
                    gps_time = gps_data['GPSTimeStamp']
                    gps_date = gps_data['GPSDateStamp']
                    metadata['datetime']['gps_timestamp'] = f"{gps_date} {gps_time[0]}:{gps_time[1]}:{gps_time[2]}"
                
                # Additional GPS fields
                for key in ['GPSSpeed', 'GPSImgDirection', 'GPSDestBearing', 'GPSProcessingMethod']:
                    if key in gps_data:
                        metadata['location'][key.lower()] = str(gps_data[key])
        
        # Method 3: ExifRead for additional metadata (IPTC, XMP, etc.)
        with open(image_path, 'rb') as f:
            exif_tags = exifread.process_file(f, details=True)
            
            for tag, value in exif_tags.items():
                tag_str = str(tag)
                value_str = str(value)
                
                # Skip thumbnail data
                if 'Thumbnail' in tag_str or 'MakerNote' in tag_str:
                    continue
                
                # IPTC metadata (copyright, keywords, etc.)
                if tag_str.startswith('IPTC'):
                    if 'Copyright' in tag_str or 'Credit' in tag_str or 'Byline' in tag_str:
                        metadata['privacy_risk'][tag_str.lower()] = value_str[:200]
                    else:
                        metadata['document'][tag_str.lower()] = value_str[:200]
                
                # XMP metadata
                elif tag_str.startswith('Image XMP'):
                    metadata['document']['xmp_data'] = 'Present (XMP metadata detected)'
                
                # Additional EXIF not caught by PIL
                elif tag_str not in [t for cat in metadata.values() for t in cat.keys()]:
                    # Check for privacy-sensitive data
                    if any(keyword in tag_str.lower() for keyword in ['serial', 'owner', 'author', 'creator', 'unique']):
                        metadata['privacy_risk'][tag_str.lower()] = value_str[:200]
                    elif len(value_str) < 200:  # Only store reasonably sized values
                        metadata['other'][tag_str] = value_str
        
        # Check for embedded thumbnail
        try:
            exif_dict = piexif.load(image_path)
            if 'thumbnail' in exif_dict and exif_dict['thumbnail']:
                metadata['technical']['embedded_thumbnail'] = f"Present ({len(exif_dict['thumbnail'])} bytes)"
        except:
            pass
        
        img.close()
    
    except Exception as e:
        print(f"Error extracting metadata: {e}")
        import traceback
        traceback.print_exc()
    
    # Remove empty categories
    metadata = {k: v for k, v in metadata.items() if v}
    
    # Add metadata count for user awareness
    total_fields = sum(len(v) for v in metadata.values())
    if total_fields > 0:
        metadata['_summary'] = {
            'total_fields_detected': total_fields,
            'categories': len(metadata) - 1  # -1 for the summary itself
        }
    
    return metadata


def remove_metadata(image_path, output_path, remove_all=True, keep_fields=None):
    """Remove metadata from image while preserving quality"""
    try:
        img = Image.open(image_path)
        
        # Get image format
        img_format = img.format
        
        # For JPEG images with EXIF
        if img_format in ['JPEG', 'JPG']:
            if remove_all:
                # Remove all EXIF data
                img.save(output_path, format='JPEG', quality=95, optimize=True)
            else:
                # Selective removal (future implementation)
                # For now, just remove all
                img.save(output_path, format='JPEG', quality=95, optimize=True)
        
        elif img_format == 'PNG':
            # PNG metadata is in info dict
            img.save(output_path, format='PNG', optimize=True)
        
        elif img_format == 'WEBP':
            img.save(output_path, format='WEBP', quality=95, method=6)
        
        else:
            # Default handling
            img.save(output_path, format=img_format, quality=95)
        
        return True
    
    except Exception as e:
        print(f"Error removing metadata: {e}")
        return False


def cleanup_old_files():
    """Background task to clean up old temporary files"""
    while True:
        try:
            current_time = datetime.now()
            for file_id, file_info in list(file_storage.items()):
                if current_time - file_info['uploaded_at'] > timedelta(minutes=app.config['FILE_CLEANUP_MINUTES']):
                    # Delete files
                    if os.path.exists(file_info['original_path']):
                        os.remove(file_info['original_path'])
                    if 'cleaned_path' in file_info and os.path.exists(file_info['cleaned_path']):
                        os.remove(file_info['cleaned_path'])
                    # Remove from storage
                    del file_storage[file_id]
                    print(f"Cleaned up files for {file_id}")
        except Exception as e:
            print(f"Cleanup error: {e}")
        
        time.sleep(60)  # Run every minute


def cleanup_temp_folder():
    """Clean up all files in temp folder on shutdown"""
    try:
        upload_folder = app.config['UPLOAD_FOLDER']
        if os.path.exists(upload_folder):
            # Remove all files in the folder
            for filename in os.listdir(upload_folder):
                file_path = os.path.join(upload_folder, filename)
                try:
                    if os.path.isfile(file_path):
                        os.remove(file_path)
                        print(f"Deleted: {filename}")
                except Exception as e:
                    print(f"Error deleting {filename}: {e}")
            print(f"✓ Temp folder cleaned on shutdown")
        
        # Clear the in-memory storage
        file_storage.clear()
    except Exception as e:
        print(f"Error during temp folder cleanup: {e}")


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    print(f"\nReceived signal {signum}, cleaning up...")
    cleanup_temp_folder()
    exit(0)


# Register cleanup handlers
atexit.register(cleanup_temp_folder)
signal.signal(signal.SIGINT, signal_handler)   # Handle Ctrl+C
signal.signal(signal.SIGTERM, signal_handler)  # Handle termination

# Start cleanup thread
cleanup_thread = threading.Thread(target=cleanup_old_files, daemon=True)
cleanup_thread.start()


@app.route('/')
def index():
    """Serve the main page"""
    return render_template('index.html')


@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle file upload and extract metadata"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Allowed: JPEG, PNG, WebP'}), 400
    
    try:
        # Generate unique file ID
        file_id = str(uuid.uuid4())
        
        # Save original file
        original_filename = secure_filename(file.filename)
        file_extension = original_filename.rsplit('.', 1)[1].lower()
        original_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{file_id}_original.{file_extension}")
        
        file.save(original_path)
        
        # Validate it's actually an image
        if not validate_image_file(original_path):
            os.remove(original_path)
            return jsonify({'error': 'Invalid or corrupted image file'}), 400
        
        # Get file size
        file_size = os.path.getsize(original_path)
        
        # Extract metadata
        metadata = extract_metadata(original_path)
        
        # Store file info
        file_storage[file_id] = {
            'original_path': original_path,
            'original_filename': original_filename,
            'file_extension': file_extension,
            'file_size': file_size,
            'metadata': metadata,
            'uploaded_at': datetime.now()
        }
        
        return jsonify({
            'file_id': file_id,
            'filename': original_filename,
            'file_size': file_size,
            'metadata': metadata,
            'preview_url': f'/api/preview/{file_id}'
        }), 200
    
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@app.route('/api/preview/<file_id>')
def preview_file(file_id):
    """Serve preview of uploaded image"""
    if file_id not in file_storage:
        return jsonify({'error': 'File not found'}), 404
    
    file_info = file_storage[file_id]
    return send_file(file_info['original_path'], mimetype=f"image/{file_info['file_extension']}")


@app.route('/api/clean/<file_id>', methods=['POST'])
def clean_metadata(file_id):
    """Remove metadata and return cleaned image"""
    if file_id not in file_storage:
        return jsonify({'error': 'File not found'}), 404
    
    file_info = file_storage[file_id]
    
    try:
        # Create cleaned file path
        cleaned_path = os.path.join(
            app.config['UPLOAD_FOLDER'], 
            f"{file_id}_cleaned.{file_info['file_extension']}"
        )
        
        # Get options from request
        data = request.get_json() or {}
        remove_all = data.get('remove_all', True)
        
        # Remove metadata
        success = remove_metadata(
            file_info['original_path'],
            cleaned_path,
            remove_all=remove_all
        )
        
        if not success:
            return jsonify({'error': 'Failed to remove metadata'}), 500
        
        # Store cleaned path
        file_storage[file_id]['cleaned_path'] = cleaned_path
        
        # Get cleaned file size
        cleaned_size = os.path.getsize(cleaned_path)
        
        # Send file as download
        return send_file(
            cleaned_path,
            as_attachment=True,
            download_name=f"cleaned_{file_info['original_filename']}",
            mimetype=f"image/{file_info['file_extension']}"
        )
    
    except Exception as e:
        return jsonify({'error': f'Cleaning failed: {str(e)}'}), 500


@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()}), 200


if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
