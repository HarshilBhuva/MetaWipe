import os
import uuid
import json
import signal
import atexit
import shutil
import threading
import time
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, send_file, render_template
from werkzeug.utils import secure_filename

# Import from our new modular file
from metadata_utils import (
    validate_image_file, 
    extract_metadata, 
    remove_metadata, 
    extract_pdf_metadata, 
    remove_pdf_metadata, 
    get_file_type, 
    create_batch_zip,
    PDF_SUPPORT
)

app = Flask(__name__)

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 30 * 1024 * 1024  # 30MB max file size per file
app.config['UPLOAD_FOLDER'] = 'temp_uploads'
app.config['ALLOWED_EXTENSIONS'] = {'jpg', 'jpeg', 'png', 'webp', 'heic', 'heif', 'tiff', 'tif', 'bmp', 'gif', 'pdf'}
app.config['FILE_CLEANUP_MINUTES'] = 2
app.config['MAX_BATCH_SIZE'] = 20  # Maximum number of files in a batch
app.config['MAX_TOTAL_BATCH_SIZE'] = 100 * 1024 * 1024  # 100MB total for batch

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Store file metadata in memory (for demo - use Redis in production)
file_storage = {}
batch_storage = {}


def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


def cleanup_old_files():
    """Background task to clean up old temporary files"""
    while True:
        try:
            current_time = datetime.now()
            # Clean file storage
            for file_id, file_info in list(file_storage.items()):
                if current_time - file_info['uploaded_at'] > timedelta(minutes=app.config['FILE_CLEANUP_MINUTES']):
                    # Delete files
                    if os.path.exists(file_info['original_path']):
                        try: os.remove(file_info['original_path'])
                        except: pass
                    if 'cleaned_path' in file_info and os.path.exists(file_info['cleaned_path']):
                        try: os.remove(file_info['cleaned_path'])
                        except: pass
                    # Remove from storage
                    del file_storage[file_id]
                    print(f"Cleaned up files for {file_id}")
            
            # Clean batch storage
            for batch_id, batch_info in list(batch_storage.items()):
                if current_time - batch_info['uploaded_at'] > timedelta(minutes=app.config['FILE_CLEANUP_MINUTES']):
                    if batch_info.get('zip_path') and os.path.exists(batch_info['zip_path']):
                        try: os.remove(batch_info['zip_path'])
                        except: pass
                    del batch_storage[batch_id]
                    print(f"Cleaned up batch {batch_id}")
                    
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
                except Exception as e:
                    print(f"Error deleting {filename}: {e}")
            print(f"✓ Temp folder cleaned on shutdown")
        
        # Clear the in-memory storage
        file_storage.clear()
        batch_storage.clear()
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
    """Handle single file upload and extract metadata"""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        allowed_formats = ', '.join(sorted(app.config['ALLOWED_EXTENSIONS']))
        return jsonify({'error': f'Invalid file type. Allowed: {allowed_formats}'}), 400
    
    try:
        # Generate unique file ID
        file_id = str(uuid.uuid4())
        
        # Save original file
        original_filename = secure_filename(file.filename)
        file_extension = original_filename.rsplit('.', 1)[1].lower()
        original_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{file_id}_original.{file_extension}")
        
        file.save(original_path)
        
        # Get file size
        file_size = os.path.getsize(original_path)
        
        # Determine file type and extract metadata
        file_type = get_file_type(original_filename)
        
        if file_type == 'pdf':
            # Validate and extract PDF metadata
            metadata = extract_pdf_metadata(original_path)
            if 'error' in metadata and not PDF_SUPPORT:
                os.remove(original_path)
                return jsonify({'error': 'PDF support not available. Please install pypdf.'}), 400
        else:
            # Validate it's actually an image
            if not validate_image_file(original_path):
                os.remove(original_path)
                return jsonify({'error': 'Invalid or corrupted image file'}), 400
            
            # Extract image metadata
            metadata = extract_metadata(original_path)
        
        # Store file info
        file_storage[file_id] = {
            'original_path': original_path,
            'original_filename': original_filename,
            'file_extension': file_extension,
            'file_type': file_type,
            'file_size': file_size,
            'metadata': metadata,
            'uploaded_at': datetime.now(),
            'batch_id': None
        }
        
        response_data = {
            'file_id': file_id,
            'filename': original_filename,
            'file_type': file_type,
            'file_size': file_size,
            'metadata': metadata
        }
        
        # Add preview URL for images and PDFs
        if file_type in ['image', 'pdf']:
            response_data['preview_url'] = f'/api/preview/{file_id}'
        
        return jsonify(response_data), 200
    
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500


@app.route('/api/batch-upload', methods=['POST'])
def batch_upload():
    """Handle batch file upload"""
    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400
    
    files = request.files.getlist('files')
    
    if not files or files[0].filename == '':
        return jsonify({'error': 'No files selected'}), 400
        
    if len(files) > app.config['MAX_BATCH_SIZE']:
        return jsonify({'error': f"Too many files. Maximum is {app.config['MAX_BATCH_SIZE']}"}), 400
    
    batch_id = str(uuid.uuid4())
    processed_files = []
    total_size = 0
    
    # Process each file
    for file in files:
        if not allowed_file(file.filename):
            processed_files.append({
                'filename': file.filename,
                'status': 'error',
                'error': 'Invalid file type'
            })
            continue
            
        try:
            # Check total size limit
            file.seek(0, os.SEEK_END)
            size = file.tell()
            file.seek(0)
            total_size += size
            
            if total_size > app.config['MAX_TOTAL_BATCH_SIZE']:
                processed_files.append({
                    'filename': file.filename,
                    'status': 'error',
                    'error': 'Batch size limit exceeded'
                })
                continue
            
            # Generate ID and save
            file_id = str(uuid.uuid4())
            original_filename = secure_filename(file.filename)
            file_extension = original_filename.rsplit('.', 1)[1].lower()
            original_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{file_id}_original.{file_extension}")
            
            file.save(original_path)
            
            # Determine type
            file_type = get_file_type(original_filename)
            metadata = {}
            
            # Validate and extract metadata
            valid = True
            if file_type == 'pdf':
                metadata = extract_pdf_metadata(original_path)
                if 'error' in metadata and not PDF_SUPPORT:
                    valid = False
            else:
                if not validate_image_file(original_path):
                    valid = False
                else:
                    metadata = extract_metadata(original_path)
            
            if not valid:
                os.remove(original_path)
                processed_files.append({
                    'filename': original_filename,
                    'status': 'error',
                    'error': 'Invalid or corrupted file'
                })
                continue
                
            # Store file info
            file_storage[file_id] = {
                'original_path': original_path,
                'original_filename': original_filename,
                'file_extension': file_extension,
                'file_type': file_type,
                'file_size': size,
                'metadata': metadata,
                'uploaded_at': datetime.now(),
                'batch_id': batch_id
            }
            
            file_response = {
                'file_id': file_id,
                'filename': original_filename,
                'status': 'success',
                'file_type': file_type,
                'file_size': size,
                'metadata': metadata
            }
            
            if file_type in ['image', 'pdf']:
                file_response['preview_url'] = f'/api/preview/{file_id}'
                
            processed_files.append(file_response)
            
        except Exception as e:
            processed_files.append({
                'filename': file.filename,
                'status': 'error',
                'error': str(e)
            })
    
    # Store batch info
    successful_ids = [f['file_id'] for f in processed_files if f['status'] == 'success']
    batch_storage[batch_id] = {
        'file_ids': successful_ids,
        'uploaded_at': datetime.now(),
        'zip_path': None
    }
    
    return jsonify({
        'batch_id': batch_id,
        'files': processed_files,
        'summary': {
            'total': len(files),
            'success': len(successful_ids),
            'failed': len(files) - len(successful_ids)
        }
    }), 200


@app.route('/api/preview/<file_id>')
def preview_file(file_id):
    """Serve preview of uploaded image or PDF"""
    if file_id not in file_storage:
        return jsonify({'error': 'File not found'}), 404
    
    file_info = file_storage[file_id]
    
    mimetype = None
    if file_info['file_type'] == 'pdf':
        mimetype = 'application/pdf'
    else:
        mimetype = f"image/{file_info['file_extension']}"
        
    return send_file(file_info['original_path'], mimetype=mimetype)


@app.route('/api/clean/<file_id>', methods=['POST'])
def clean_metadata(file_id):
    """Remove metadata and return cleaned file"""
    if file_id not in file_storage:
        return jsonify({'error': 'File not found'}), 404
    
    file_info = file_storage[file_id]
    
    try:
        # Determine output extension (HEIC converts to JPG)
        output_ext = file_info['file_extension']
        if output_ext in ['heic', 'heif']:
            output_ext = 'jpg'
        
        # Create cleaned file path
        cleaned_path = os.path.join(
            app.config['UPLOAD_FOLDER'], 
            f"{file_id}_cleaned.{output_ext}"
        )
        
        # Get options from request
        data = request.get_json() or {}
        remove_all = data.get('remove_all', True)
        
        # Remove metadata based on file type
        if file_info['file_type'] == 'pdf':
            success = remove_pdf_metadata(
                file_info['original_path'],
                cleaned_path
            )
            mimetype = 'application/pdf'
        else:
            success = remove_metadata(
                file_info['original_path'],
                cleaned_path,
                remove_all=remove_all
            )
            mimetype = f"image/{output_ext}"
        
        if not success:
            return jsonify({'error': 'Failed to remove metadata'}), 500
        
        # Store cleaned path
        file_storage[file_id]['cleaned_path'] = cleaned_path
        
        # Determine download filename
        original_name = file_info['original_filename']
        if file_info['file_extension'] in ['heic', 'heif']:
            # Change extension for HEIC files
            original_name = original_name.rsplit('.', 1)[0] + '.jpg'
        
        # Send file as download
        return send_file(
            cleaned_path,
            as_attachment=True,
            download_name=f"cleaned_{original_name}",
            mimetype=mimetype
        )
    
    except Exception as e:
        return jsonify({'error': f'Cleaning failed: {str(e)}'}), 500


@app.route('/api/batch-clean', methods=['POST'])
def batch_clean():
    """Clean multiple files and return ZIP"""
    data = request.get_json() or {}
    batch_id = data.get('batch_id')
    file_ids = data.get('file_ids', [])
    
    if not batch_id and not file_ids:
        return jsonify({'error': 'No batch_id or file_ids provided'}), 400
        
    # If batch_id provided, use files from that batch
    if batch_id and batch_id in batch_storage:
        file_ids = batch_storage[batch_id]['file_ids']
    
    if not file_ids:
        return jsonify({'error': 'No files to process'}), 400
        
    cleaned_count = 0
    failed_count = 0
    
    # Process each file
    for file_id in file_ids:
        if file_id not in file_storage:
            continue
            
        file_info = file_storage[file_id]
        
        try:
            # Determine output extension
            output_ext = file_info['file_extension']
            if output_ext in ['heic', 'heif']:
                output_ext = 'jpg'
            
            cleaned_path = os.path.join(
                app.config['UPLOAD_FOLDER'], 
                f"{file_id}_cleaned.{output_ext}"
            )
            
            # Skip if already cleaned
            if 'cleaned_path' in file_info and os.path.exists(file_info['cleaned_path']):
                cleaned_count += 1
                continue
                
            # Clean based on type
            if file_info['file_type'] == 'pdf':
                success = remove_pdf_metadata(file_info['original_path'], cleaned_path)
            else:
                success = remove_metadata(file_info['original_path'], cleaned_path)
                
            if success:
                file_storage[file_id]['cleaned_path'] = cleaned_path
                cleaned_count += 1
            else:
                failed_count += 1
                
        except Exception as e:
            print(f"Error cleaning {file_id}: {e}")
            failed_count += 1
    
    if cleaned_count == 0:
        return jsonify({'error': 'Failed to clean any files'}), 500
        
    # Create ZIP
    zip_filename = f"batch_cleaned_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    zip_path = os.path.join(app.config['UPLOAD_FOLDER'], zip_filename)
    
    if create_batch_zip(file_ids, file_storage, zip_path):
        if batch_id and batch_id in batch_storage:
            batch_storage[batch_id]['zip_path'] = zip_path
            
        return send_file(
            zip_path,
            as_attachment=True,
            download_name=zip_filename,
            mimetype='application/zip'
        )
    else:
        return jsonify({'error': 'Failed to create ZIP archive'}), 500


@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()}), 200


if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)
