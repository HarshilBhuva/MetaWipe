---
description: Implementation plan for batch processing and extended file format support
---

# MetaWipe Enhancement Plan
## Batch Processing + Extended File Formats (Images & PDF)

**Features to Implement:**
1. Batch Processing (multiple file upload/processing)
2. Additional Image Format Support (HEIC, TIFF, BMP, GIF)
3. PDF Metadata Removal

---

## 📋 Phase 1: Backend Infrastructure

### Step 1.1: Install Additional Dependencies
```bash
pip install PyPDF2 pillow-heif pypdf
```

**New dependencies:**
- `PyPDF2` or `pypdf` - PDF metadata handling
- `pillow-heif` - HEIC/HEIF support (iPhone photos)
- Standard Pillow already supports TIFF, BMP, GIF

### Step 1.2: Update Configuration (app.py)
- Extend `ALLOWED_EXTENSIONS` to include: `heic`, `heif`, `tiff`, `tif`, `bmp`, `gif`, `pdf`
- Add `MAX_BATCH_SIZE` config (e.g., 20 files)
- Add `MAX_TOTAL_BATCH_SIZE` config (e.g., 100MB total)

### Step 1.3: Create PDF Metadata Handler
**New function:** `extract_pdf_metadata(pdf_path)`
- Extract: Author, Creator, Producer, Title, Subject, Keywords
- Extract: Creation Date, Modification Date
- Extract: PDF version, page count
- Categorize similar to image metadata

**New function:** `remove_pdf_metadata(pdf_path, output_path)`
- Remove all metadata fields
- Preserve PDF structure and content
- Maintain quality

### Step 1.4: Enhance Image Format Support
**Update:** `validate_image_file(file_path)`
- Add HEIC/HEIF validation
- Add TIFF validation
- Add BMP validation
- Add GIF validation (check for animation)

**Update:** `extract_metadata(image_path)`
- Handle HEIC-specific metadata
- Handle TIFF multi-page support
- Handle GIF animation metadata
- Preserve existing EXIF extraction logic

**Update:** `remove_metadata(image_path, output_path)`
- Add HEIC cleaning logic
- Add TIFF cleaning logic
- Add BMP cleaning logic
- Add GIF cleaning logic (preserve animation)

---

## 📋 Phase 2: Batch Processing Backend

### Step 2.1: Create Batch Upload Endpoint
**New endpoint:** `POST /api/batch-upload`

**Request:**
- Accept multiple files via `request.files.getlist('files')`
- Validate total count (max 20 files)
- Validate total size (max 100MB)
- Validate each file type

**Response:**
```json
{
  "batch_id": "uuid",
  "files": [
    {
      "file_id": "uuid",
      "filename": "image1.jpg",
      "status": "success",
      "metadata": {...},
      "preview_url": "/api/preview/uuid"
    },
    {
      "file_id": "uuid",
      "filename": "document.pdf",
      "status": "success",
      "metadata": {...},
      "file_type": "pdf"
    },
    {
      "file_id": "uuid",
      "filename": "corrupted.jpg",
      "status": "error",
      "error": "Invalid file"
    }
  ],
  "summary": {
    "total": 10,
    "success": 9,
    "failed": 1
  }
}
```

### Step 2.2: Create Batch Cleaning Endpoint
**New endpoint:** `POST /api/batch-clean`

**Request:**
```json
{
  "batch_id": "uuid",
  "file_ids": ["uuid1", "uuid2", "uuid3"],
  "remove_all": true
}
```

**Response:**
- Create ZIP file containing all cleaned files
- Return ZIP as download
- Include summary.txt with processing details

**New function:** `create_batch_zip(file_ids, output_path)`
- Collect all cleaned files
- Create ZIP archive
- Add metadata summary file
- Return ZIP path

### Step 2.3: Update File Storage Structure
**Enhance:** `file_storage` dictionary
```python
file_storage = {
  "file_id": {
    "original_path": "...",
    "cleaned_path": "...",
    "file_type": "image" | "pdf",
    "format": "jpeg" | "png" | "pdf" | "heic" | ...,
    "batch_id": "uuid" | None,
    ...
  }
}

batch_storage = {
  "batch_id": {
    "file_ids": ["uuid1", "uuid2"],
    "uploaded_at": datetime,
    "zip_path": "..." | None
  }
}
```

---

## 📋 Phase 3: Frontend Updates

### Step 3.1: Update HTML (templates/index.html)
- Change file input to accept multiple files: `<input type="file" multiple>`
- Update accepted file types in input
- Add batch upload UI section
- Add progress indicators for each file
- Add "Select All" / "Deselect All" buttons
- Add individual file preview cards

### Step 3.2: Update JavaScript (static/script.js)
**New function:** `handleBatchUpload(files)`
- Validate file count and total size
- Show upload progress for each file
- Handle individual file errors
- Display all metadata in expandable cards

**New function:** `handleBatchClean(fileIds)`
- Send batch clean request
- Show processing progress
- Download ZIP file
- Show success summary

**Update:** File selection UI
- Show file list with thumbnails
- Show file size and format
- Allow individual file removal
- Show total batch size

### Step 3.3: Update CSS (static/style.css)
- Add batch upload container styles
- Add file card grid layout
- Add progress bar styles
- Add batch summary styles
- Add ZIP download button styles

---

## 📋 Phase 4: File Type Specific Implementations

### Step 4.1: HEIC/HEIF Support
```python
import pillow_heif
from PIL import Image

def handle_heic(file_path):
    # Register HEIF opener
    pillow_heif.register_heif_opener()
    
    # Open and process as normal PIL Image
    img = Image.open(file_path)
    # Extract metadata using existing logic
    # Clean metadata using existing logic
```

### Step 4.2: PDF Support
```python
from pypdf import PdfReader, PdfWriter

def extract_pdf_metadata(pdf_path):
    reader = PdfReader(pdf_path)
    metadata = reader.metadata
    
    return {
        'document': {
            'title': metadata.get('/Title', ''),
            'author': metadata.get('/Author', ''),
            'subject': metadata.get('/Subject', ''),
            'creator': metadata.get('/Creator', ''),
            'producer': metadata.get('/Producer', ''),
            'keywords': metadata.get('/Keywords', '')
        },
        'datetime': {
            'created': metadata.get('/CreationDate', ''),
            'modified': metadata.get('/ModDate', '')
        },
        'technical': {
            'pages': len(reader.pages),
            'pdf_version': reader.pdf_header
        }
    }

def remove_pdf_metadata(pdf_path, output_path):
    reader = PdfReader(pdf_path)
    writer = PdfWriter()
    
    # Copy all pages
    for page in reader.pages:
        writer.add_page(page)
    
    # Write without metadata
    with open(output_path, 'wb') as output_file:
        writer.write(output_file)
```

### Step 4.3: GIF Animation Preservation
```python
def remove_gif_metadata(gif_path, output_path):
    img = Image.open(gif_path)
    
    # Check if animated
    is_animated = getattr(img, 'is_animated', False)
    
    if is_animated:
        # Preserve animation
        frames = []
        durations = []
        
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
    else:
        # Single frame GIF
        img.save(output_path, format='GIF', optimize=True)
```

---

## 📋 Phase 5: UI/UX Enhancements

### Step 5.1: Batch Upload Interface
**Layout:**
```
┌─────────────────────────────────────┐
│  📁 Batch Upload (3 files selected) │
├─────────────────────────────────────┤
│  ┌───┐ image1.jpg    2.3 MB  [×]   │
│  │img│ ✓ Uploaded                   │
│  └───┘                               │
│                                      │
│  ┌───┐ photo.heic    4.1 MB  [×]   │
│  │img│ ⏳ Uploading... 45%          │
│  └───┘                               │
│                                      │
│  ┌───┐ document.pdf  1.8 MB  [×]   │
│  │pdf│ ❌ Error: Invalid file       │
│  └───┘                               │
├─────────────────────────────────────┤
│  Total: 8.2 MB / 100 MB             │
│  [Select All] [Clear All]           │
│  [Upload Batch] [Clean All & Download ZIP] │
└─────────────────────────────────────┘
```

### Step 5.2: Progress Indicators
- Individual file upload progress bars
- Batch processing spinner
- ZIP creation progress
- Success/error badges per file

### Step 5.3: Metadata Display for Batch
- Tabbed interface (one tab per file)
- Collapsible metadata sections
- Quick summary view
- Export all metadata as JSON

---

## 📋 Phase 6: Testing & Validation

### Step 6.1: Test Cases
- [ ] Upload single HEIC file
- [ ] Upload single PDF file
- [ ] Upload batch of mixed formats (JPG, PNG, PDF, HEIC)
- [ ] Upload batch exceeding file count limit
- [ ] Upload batch exceeding size limit
- [ ] Upload corrupted files in batch
- [ ] Clean batch and download ZIP
- [ ] Verify GIF animation preservation
- [ ] Verify PDF content preservation
- [ ] Test cleanup on shutdown with batch files

### Step 6.2: Edge Cases
- [ ] Empty file upload
- [ ] Duplicate filenames in batch
- [ ] Very large PDF (100+ pages)
- [ ] Animated GIF with 100+ frames
- [ ] HEIC with embedded depth map
- [ ] Password-protected PDF

---

## 📋 Phase 7: Documentation Updates

### Step 7.1: Update README.md
- Add new supported formats
- Add batch processing instructions
- Add screenshots of batch UI
- Update feature list

### Step 7.2: Update requirements.txt
```
Flask==3.0.0
Pillow==10.1.0
piexif==1.1.3
ExifRead==3.0.0
Werkzeug==3.0.0
pillow-heif==0.15.0
pypdf==4.0.0
```

### Step 7.3: Add Usage Examples
- How to batch upload
- How to clean multiple files
- Supported format examples

---

## 🎯 Implementation Order

### Sprint 1: Core Infrastructure (2-3 hours)
1. Install dependencies
2. Update configuration
3. Add PDF metadata extraction/removal
4. Add HEIC support
5. Test individual file types

### Sprint 2: Batch Backend (2-3 hours)
6. Create batch upload endpoint
7. Create batch clean endpoint
8. Implement ZIP creation
9. Update storage structure
10. Test batch operations

### Sprint 3: Frontend (3-4 hours)
11. Update HTML for multi-file input
12. Create batch upload UI
13. Add progress indicators
14. Add file preview cards
15. Style batch interface

### Sprint 4: Polish & Testing (2-3 hours)
16. Test all file formats
17. Test batch operations
18. Fix bugs
19. Update documentation
20. Final QA

**Total Estimated Time: 9-13 hours**

---

## 🚨 Potential Challenges

1. **HEIC Support on Windows**: May require additional system libraries
2. **PDF Complexity**: Some PDFs may have encrypted metadata
3. **GIF Animation**: Large animated GIFs may consume memory
4. **ZIP Size**: Large batches may create huge ZIP files
5. **Concurrent Processing**: Need to handle multiple uploads efficiently

---

## ✅ Success Criteria

- [ ] Successfully upload and clean 20 mixed-format files
- [ ] PDF metadata completely removed
- [ ] HEIC files processed correctly
- [ ] GIF animations preserved
- [ ] ZIP download works smoothly
- [ ] UI remains responsive during batch processing
- [ ] All files cleaned up on shutdown
- [ ] No memory leaks with large batches

---

## 🔄 Future Enhancements (Post-Implementation)

- Parallel processing using multiprocessing
- Real-time progress via WebSockets
- Drag-and-drop file reordering
- Selective cleaning per file in batch
- Cloud storage integration (S3, Google Drive)
- Email delivery for large batches

---

**Ready to start implementation? Let's begin with Sprint 1!** 🚀
