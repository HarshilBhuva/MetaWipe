import os
import json
import zipfile
from datetime import datetime
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
import piexif
import exifread

# PDF support
try:
    from pypdf import PdfReader, PdfWriter
    PDF_SUPPORT = True
except ImportError:
    PDF_SUPPORT = False
    print("Warning: pypdf not installed. PDF support disabled.")

# HEIC support
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    HEIC_SUPPORT = True
except ImportError:
    HEIC_SUPPORT = False
    print("Warning: pillow-heif not installed. HEIC support disabled.")

def validate_image_file(file_path):
    """Validate that the file is actually an image using magic bytes"""
    try:
        with Image.open(file_path) as img:
            img.verify()
        return True
    except Exception:
        return False

def get_file_type(filename):
    """Determine if file is image or PDF"""
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    if ext == 'pdf':
        return 'pdf'
    else:
        return 'image'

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
        
        elif img_format == 'GIF':
            # Handle GIF with animation preservation
            is_animated = getattr(img, 'is_animated', False)
            
            if is_animated:
                # Preserve animation
                frames = []
                durations = []
                
                try:
                    for frame in range(img.n_frames):
                        img.seek(frame)
                        frames.append(img.copy())
                        durations.append(img.info.get('duration', 100))
                    
                    # Save without metadata but with animation
                    frames[0].save(
                        output_path,
                        save_all=True,
                        append_images=frames[1:],
                        duration=durations,
                        loop=0,
                        optimize=True
                    )
                except Exception as e:
                    print(f"Error preserving GIF animation: {e}")
                    img.save(output_path, format='GIF', optimize=True)
            else:
                # Single frame GIF
                img.save(output_path, format='GIF', optimize=True)
        
        elif img_format in ['TIFF', 'TIF']:
            # TIFF support
            img.save(output_path, format='TIFF', compression='tiff_deflate')
        
        elif img_format == 'BMP':
            # BMP support
            img.save(output_path, format='BMP')
        
        elif img_format in ['HEIC', 'HEIF']:
            # HEIC/HEIF - convert to JPEG for compatibility
            # (most systems can't save HEIC directly)
            rgb_img = img.convert('RGB')
            output_path = output_path.rsplit('.', 1)[0] + '.jpg'
            rgb_img.save(output_path, format='JPEG', quality=95, optimize=True)
        
        else:
            # Default handling
            img.save(output_path, format=img_format, quality=95)
        
        img.close()
        return True
    
    except Exception as e:
        print(f"Error removing metadata: {e}")
        return False

def extract_pdf_metadata(pdf_path):
    """Extract comprehensive metadata from PDF"""
    if not PDF_SUPPORT:
        return {'error': 'PDF support not available'}
    
    metadata = {
        'document': {},
        'datetime': {},
        'technical': {},
        'privacy_risk': {}
    }
    
    try:
        reader = PdfReader(pdf_path)
        pdf_metadata = reader.metadata
        
        if pdf_metadata:
            # Document information
            if pdf_metadata.get('/Title'):
                metadata['document']['title'] = str(pdf_metadata.get('/Title'))
            if pdf_metadata.get('/Subject'):
                metadata['document']['subject'] = str(pdf_metadata.get('/Subject'))
            if pdf_metadata.get('/Keywords'):
                metadata['document']['keywords'] = str(pdf_metadata.get('/Keywords'))
            
            # Privacy-sensitive information
            if pdf_metadata.get('/Author'):
                metadata['privacy_risk']['author'] = str(pdf_metadata.get('/Author'))
            if pdf_metadata.get('/Creator'):
                metadata['privacy_risk']['creator'] = str(pdf_metadata.get('/Creator'))
            if pdf_metadata.get('/Producer'):
                metadata['privacy_risk']['producer'] = str(pdf_metadata.get('/Producer'))
            
            # Date/time information
            if pdf_metadata.get('/CreationDate'):
                metadata['datetime']['created'] = str(pdf_metadata.get('/CreationDate'))
            if pdf_metadata.get('/ModDate'):
                metadata['datetime']['modified'] = str(pdf_metadata.get('/ModDate'))
        
        # Technical information
        metadata['technical']['pages'] = len(reader.pages)
        metadata['technical']['pdf_version'] = reader.pdf_header
        
        # Check for encryption
        if reader.is_encrypted:
            metadata['technical']['encrypted'] = 'Yes'
        
        # Remove empty categories
        metadata = {k: v for k, v in metadata.items() if v}
        
        # Add metadata count
        total_fields = sum(len(v) for v in metadata.values())
        if total_fields > 0:
            metadata['_summary'] = {
                'total_fields_detected': total_fields,
                'categories': len(metadata) - 1
            }
        
    except Exception as e:
        print(f"Error extracting PDF metadata: {e}")
        metadata['error'] = str(e)
    
    return metadata

def remove_pdf_metadata(pdf_path, output_path):
    """Remove metadata from PDF while preserving content"""
    if not PDF_SUPPORT:
        return False
    
    try:
        reader = PdfReader(pdf_path)
        writer = PdfWriter()
        
        # Copy all pages without metadata
        for page in reader.pages:
            writer.add_page(page)
        
        # Write without metadata
        with open(output_path, 'wb') as output_file:
            writer.write(output_file)
        
        return True
    
    except Exception as e:
        print(f"Error removing PDF metadata: {e}")
        return False

def create_batch_zip(file_ids, file_storage, output_path):
    """Create ZIP file containing all cleaned files"""
    try:
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            summary_lines = []
            summary_lines.append("MetaWipe Batch Processing Summary")
            summary_lines.append("=" * 50)
            summary_lines.append(f"Processed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            summary_lines.append(f"Total Files: {len(file_ids)}")
            summary_lines.append("")
            
            for file_id in file_ids:
                if file_id in file_storage:
                    file_info = file_storage[file_id]
                    
                    if 'cleaned_path' in file_info and os.path.exists(file_info['cleaned_path']):
                        # Add cleaned file to ZIP
                        cleaned_filename = f"cleaned_{file_info['original_filename']}"
                        zipf.write(file_info['cleaned_path'], cleaned_filename)
                        
                        # Add to summary
                        summary_lines.append(f"✓ {file_info['original_filename']}")
                        summary_lines.append(f"  Original size: {file_info['file_size']} bytes")
                        summary_lines.append(f"  Cleaned size: {os.path.getsize(file_info['cleaned_path'])} bytes")
                        summary_lines.append("")
            
            # Add summary file to ZIP
            summary_content = "\n".join(summary_lines)
            zipf.writestr("SUMMARY.txt", summary_content)
        
        return True
    
    except Exception as e:
        print(f"Error creating ZIP: {e}")
        return False
