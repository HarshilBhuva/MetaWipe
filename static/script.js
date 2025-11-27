// ===== State Management =====
let currentFileId = null;
let currentMetadata = null;
let currentBatchId = null;
let currentBatchFiles = [];

// ===== DOM Elements =====
const uploadSection = document.getElementById('upload-section');
const metadataSection = document.getElementById('metadata-section');
const batchSection = document.getElementById('batch-section');
const loadingState = document.getElementById('loading-state');
const loadingText = document.getElementById('loading-text');
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');

// Single File Elements
const backButton = document.getElementById('back-button');
const removeAllBtn = document.getElementById('remove-all-btn');
const cancelBtn = document.getElementById('cancel-btn');
const previewImage = document.getElementById('preview-image');
const previewPdf = document.getElementById('preview-pdf');
const fileName = document.getElementById('file-name');
const fileSize = document.getElementById('file-size');
const metadataContent = document.getElementById('metadata-content');
const noMetadata = document.getElementById('no-metadata');

// Batch Elements
const batchBackButton = document.getElementById('batch-back-button');
const batchCleanBtn = document.getElementById('batch-clean-btn');
const batchTotalFiles = document.getElementById('batch-total-files');
const batchTotalSize = document.getElementById('batch-total-size');
const batchFileList = document.getElementById('batch-file-list');

const toastContainer = document.getElementById('toast-container');

// ===== Utility Functions =====
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const icons = {
        success: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>',
        error: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10 14l2-2m0 0l2-2m-2 2l-2-2m2 2l2 2m7-2a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>',
        warning: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>',
        info: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/></svg>'
    };

    toast.innerHTML = `
        <div class="toast-icon">${icons[type] || icons.info}</div>
        <div class="toast-message">${message}</div>
    `;

    toastContainer.appendChild(toast);

    // Auto remove after 4 seconds
    setTimeout(() => {
        toast.style.animation = 'slideOutRight 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

function showSection(section) {
    uploadSection.classList.add('hidden');
    metadataSection.classList.add('hidden');
    batchSection.classList.add('hidden');
    loadingState.classList.add('hidden');

    if (section === 'upload') {
        uploadSection.classList.remove('hidden');
    } else if (section === 'metadata') {
        metadataSection.classList.remove('hidden');
    } else if (section === 'batch') {
        batchSection.classList.remove('hidden');
    } else if (section === 'loading') {
        uploadSection.classList.remove('hidden');
        loadingState.classList.remove('hidden');
    }
}

// ===== File Upload Handling =====
function handleFiles(files) {
    if (!files || files.length === 0) return;

    // Check if multiple files
    if (files.length > 1) {
        uploadBatch(files);
    } else {
        // Single file
        const file = files[0];

        // Validate file type
        // Note: We accept more types now, validation happens on backend mostly
        // but we can do a quick check
        const ext = file.name.split('.').pop().toLowerCase();
        const validExts = ['jpg', 'jpeg', 'png', 'webp', 'heic', 'heif', 'tiff', 'tif', 'bmp', 'gif', 'pdf'];

        if (!validExts.includes(ext)) {
            showToast('Invalid file type.', 'error');
            return;
        }

        // Validate file size (30MB for single)
        const maxSize = 30 * 1024 * 1024;
        if (file.size > maxSize) {
            showToast('File too large. Maximum size is 30MB.', 'error');
            return;
        }

        uploadFile(file);
    }
}

async function parseResponse(response) {
    const contentType = response.headers.get('content-type');
    if (contentType && contentType.includes('application/json')) {
        return await response.json();
    } else {
        // If not JSON, it's likely an HTML error page (e.g. 413 Too Large, 500 Server Error)
        const text = await response.text();
        // Try to extract a meaningful message if it's HTML
        if (text.includes('<!DOCTYPE html>')) {
            if (response.status === 413) return { error: 'File too large (Max 30MB)' };
            if (response.status === 404) return { error: 'Resource not found' };
            if (response.status === 500) return { error: 'Server error' };
            return { error: `Server returned ${response.status} ${response.statusText}` };
        }
        return { error: text || response.statusText };
    }
}

async function uploadFile(file) {
    loadingText.textContent = "Analyzing your file...";
    showSection('loading');

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        const data = await parseResponse(response);

        if (!response.ok) {
            throw new Error(data.error || 'Upload failed');
        }

        currentFileId = data.file_id;
        currentMetadata = data.metadata;

        displayMetadata(data);
        showSection('metadata');
        showToast('File uploaded successfully!', 'success');

    } catch (error) {
        console.error('Upload error:', error);
        showToast(error.message || 'Failed to upload file', 'error');
        showSection('upload');
    }
}

async function uploadBatch(files) {
    if (files.length > 20) {
        showToast('Maximum 20 files allowed in a batch.', 'error');
        return;
    }

    loadingText.textContent = `Uploading and analyzing ${files.length} files...`;
    showSection('loading');

    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
        formData.append('files', files[i]);
    }

    try {
        const response = await fetch('/api/batch-upload', {
            method: 'POST',
            body: formData
        });

        const data = await parseResponse(response);

        if (!response.ok) {
            throw new Error(data.error || 'Batch upload failed');
        }

        currentBatchId = data.batch_id;
        currentBatchFiles = data.files;

        displayBatch(data);
        showSection('batch');
        showToast(`Batch uploaded: ${data.summary.success} successful, ${data.summary.failed} failed`, 'success');

    } catch (error) {
        console.error('Batch upload error:', error);
        showToast(error.message || 'Failed to upload batch', 'error');
        showSection('upload');
    }
}

// ===== Metadata Display =====
function displayMetadata(data) {
    // Set preview image or icon
    if (data.file_type === 'image') {
        previewImage.src = data.preview_url;
        previewImage.style.display = 'block';
        if (previewPdf) previewPdf.style.display = 'none';
    } else if (data.file_type === 'pdf') {
        if (previewPdf) {
            previewPdf.src = data.preview_url;
            previewPdf.style.display = 'block';
        }
        previewImage.style.display = 'none';
    } else {
        // For others
        previewImage.src = '';
        previewImage.style.display = 'none';
        if (previewPdf) previewPdf.style.display = 'none';
    }

    // Set file info
    fileName.textContent = data.filename;
    fileSize.textContent = formatFileSize(data.file_size);

    // Clear previous metadata
    metadataContent.innerHTML = '';

    // Check if metadata exists
    const hasMetadata = Object.keys(data.metadata).length > 0;

    if (!hasMetadata) {
        noMetadata.classList.remove('hidden');
        metadataContent.classList.add('hidden');
        removeAllBtn.disabled = true;
        removeAllBtn.style.opacity = '0.5';
        removeAllBtn.style.cursor = 'not-allowed';
        return;
    }

    noMetadata.classList.add('hidden');
    metadataContent.classList.remove('hidden');
    removeAllBtn.disabled = false;
    removeAllBtn.style.opacity = '1';
    removeAllBtn.style.cursor = 'pointer';

    // Category icons
    const categoryIcons = {
        camera: '📷',
        location: '📍',
        datetime: '📅',
        software: '💻',
        document: '📄',
        technical: '⚙️',
        privacy_risk: '⚠️',
        _summary: '📊',
        other: '📋'
    };

    // Category titles
    const categoryTitles = {
        camera: 'Camera Information',
        location: 'Location Data',
        datetime: 'Date & Time',
        software: 'Software',
        document: 'Document Info',
        technical: 'Technical Details',
        privacy_risk: 'Privacy Risk Data',
        _summary: 'Summary',
        other: 'Other Information'
    };

    // Render each category (skip _summary as it's just counts)
    Object.entries(data.metadata).forEach(([category, fields]) => {
        if (Object.keys(fields).length === 0) return;
        if (category === '_summary') return; // Skip summary - just metadata about metadata

        const categoryDiv = document.createElement('div');
        categoryDiv.className = 'metadata-category';

        const header = document.createElement('div');
        header.className = 'category-header';
        header.innerHTML = `
            <span class="category-icon">${categoryIcons[category] || '📋'}</span>
            <span class="category-title">${categoryTitles[category] || category}</span>
        `;
        categoryDiv.appendChild(header);

        // Render fields
        Object.entries(fields).forEach(([key, value]) => {
            const item = document.createElement('div');
            item.className = 'metadata-item';
            item.innerHTML = `
                <span class="metadata-key">${key.replace(/_/g, ' ')}</span>
                <span class="metadata-value">${value}</span>
            `;
            categoryDiv.appendChild(item);
        });

        metadataContent.appendChild(categoryDiv);
    });
}

function displayBatch(data) {
    batchFileList.innerHTML = '';
    batchTotalFiles.textContent = data.summary.total;

    // Calculate total size
    let totalSize = 0;

    data.files.forEach(file => {

        if (file.file_size) {
            totalSize += file.file_size;
        }

        const fileCard = document.createElement('div');
        fileCard.className = `file-card ${file.status}`;

        // Determine icon/thumbnail
        let thumbnailHtml = '';
        if (file.status === 'success' && file.file_type === 'image') {
            thumbnailHtml = `<img src="${file.preview_url}" alt="Preview">`;
        } else {
            const icon = file.file_type === 'pdf' ?
                '<svg class="file-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>' :
                '<svg class="file-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><circle cx="8.5" cy="8.5" r="1.5"></circle><polyline points="21 15 16 10 5 21"></polyline></svg>';
            thumbnailHtml = icon;
        }

        // Metadata count
        let metaCount = 0;
        if (file.metadata && file.metadata._summary) {
            metaCount = file.metadata._summary.total_fields_detected;
        }

        fileCard.innerHTML = `
            <div class="file-thumbnail">
                ${thumbnailHtml}
            </div>
            <div class="file-details">
                <div class="file-name" title="${file.filename}">${file.filename}</div>
                <div class="file-meta">
                    <span>${file.file_type ? file.file_type.toUpperCase() : 'UNKNOWN'}</span>
                    <span>•</span>
                    <span>${metaCount} metadata fields</span>
                    ${file.file_size ? `<span>• ${formatFileSize(file.file_size)}</span>` : ''}
                </div>
                <div class="file-status status-${file.status}">
                    ${file.status === 'success' ? 'Ready to clean' : file.error}
                </div>
            </div>
        `;

        batchFileList.appendChild(fileCard);
    });

    // Update total size text
    batchTotalSize.textContent = totalSize > 0 ? formatFileSize(totalSize) : "Unknown Size";
}

// ===== Metadata Removal =====
async function removeMetadata() {
    if (!currentFileId) return;

    removeAllBtn.disabled = true;
    removeAllBtn.innerHTML = `
        <div style="width: 20px; height: 20px; border: 2px solid white; border-top-color: transparent; border-radius: 50%; animation: spin 1s linear infinite;"></div>
        Processing...
    `;

    try {
        const response = await fetch(`/api/clean/${currentFileId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                remove_all: true
            })
        });

        if (!response.ok) {
            const data = await parseResponse(response);
            throw new Error(data.error || 'Failed to remove metadata');
        }

        // Download the cleaned file
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;

        // Get filename from header or fallback
        const contentDisposition = response.headers.get('Content-Disposition');
        let filename = `cleaned_${fileName.textContent}`;
        if (contentDisposition) {
            const filenameMatch = contentDisposition.match(/filename="?([^"]+)"?/);
            if (filenameMatch) filename = filenameMatch[1];
        }

        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);

        showToast('Metadata removed successfully! File downloaded.', 'success');

        // Reset after a delay
        setTimeout(() => {
            resetApp();
        }, 2000);

    } catch (error) {
        console.error('Removal error:', error);
        showToast(error.message || 'Failed to remove metadata', 'error');

        // Reset button
        removeAllBtn.disabled = false;
        removeAllBtn.innerHTML = `
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="3 6 5 6 21 6"/>
                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
            </svg>
            Remove All Metadata
        `;
    }
}

async function removeBatchMetadata() {
    if (!currentBatchId) return;

    batchCleanBtn.disabled = true;
    batchCleanBtn.innerHTML = `
        <div style="width: 20px; height: 20px; border: 2px solid white; border-top-color: transparent; border-radius: 50%; animation: spin 1s linear infinite;"></div>
        Processing Batch...
    `;

    try {
        const response = await fetch('/api/batch-clean', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                batch_id: currentBatchId
            })
        });

        if (!response.ok) {
            const data = await parseResponse(response);
            throw new Error(data.error || 'Failed to process batch');
        }

        // Download ZIP
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `batch_cleaned_${new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')}.zip`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);

        showToast('Batch processed successfully! ZIP downloaded.', 'success');

        setTimeout(() => {
            resetApp();
        }, 2000);

    } catch (error) {
        console.error('Batch removal error:', error);
        showToast(error.message || 'Failed to process batch', 'error');

        batchCleanBtn.disabled = false;
        batchCleanBtn.innerHTML = `
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                <polyline points="3 6 5 6 21 6" />
                <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
            </svg>
            Clean All & Download ZIP
        `;
    }
}

function resetApp() {
    currentFileId = null;
    currentMetadata = null;
    currentBatchId = null;
    currentBatchFiles = [];
    fileInput.value = '';
    showSection('upload');

    // Reset buttons
    removeAllBtn.disabled = false;
    removeAllBtn.innerHTML = `
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="3 6 5 6 21 6"/>
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
        </svg>
        Remove All Metadata
    `;

    batchCleanBtn.disabled = false;
    batchCleanBtn.innerHTML = `
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="3 6 5 6 21 6" />
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
        </svg>
        Clean All & Download ZIP
    `;
}

// ===== Event Listeners =====

// Upload zone click
uploadZone.addEventListener('click', () => {
    fileInput.click();
});

// File input change
fileInput.addEventListener('change', (e) => {
    handleFiles(e.target.files);
});

// Drag and drop
uploadZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    uploadZone.classList.add('drag-over');
});

uploadZone.addEventListener('dragleave', () => {
    uploadZone.classList.remove('drag-over');
});

uploadZone.addEventListener('drop', (e) => {
    e.preventDefault();
    uploadZone.classList.remove('drag-over');
    handleFiles(e.dataTransfer.files);
});

// Back buttons
backButton.addEventListener('click', resetApp);
batchBackButton.addEventListener('click', resetApp);

// Cancel button
cancelBtn.addEventListener('click', resetApp);

// Remove buttons
removeAllBtn.addEventListener('click', removeMetadata);
batchCleanBtn.addEventListener('click', removeBatchMetadata);

// Prevent default drag behavior on document
document.addEventListener('dragover', (e) => e.preventDefault());
document.addEventListener('drop', (e) => e.preventDefault());

// ===== Initialize =====
console.log('Metadata Wipe initialized');
showToast('Welcome! Upload images to get started.', 'info');
