// ===== State Management =====
let currentFileId = null;
let currentMetadata = null;

// ===== DOM Elements =====
const uploadSection = document.getElementById('upload-section');
const metadataSection = document.getElementById('metadata-section');
const loadingState = document.getElementById('loading-state');
const uploadZone = document.getElementById('upload-zone');
const fileInput = document.getElementById('file-input');
const backButton = document.getElementById('back-button');
const removeAllBtn = document.getElementById('remove-all-btn');
const cancelBtn = document.getElementById('cancel-btn');
const previewImage = document.getElementById('preview-image');
const fileName = document.getElementById('file-name');
const fileSize = document.getElementById('file-size');
const metadataContent = document.getElementById('metadata-content');
const noMetadata = document.getElementById('no-metadata');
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
    loadingState.classList.add('hidden');

    if (section === 'upload') {
        uploadSection.classList.remove('hidden');
    } else if (section === 'metadata') {
        metadataSection.classList.remove('hidden');
    } else if (section === 'loading') {
        uploadSection.classList.remove('hidden');
        loadingState.classList.remove('hidden');
    }
}

// ===== File Upload Handling =====
function handleFileSelect(file) {
    if (!file) return;

    // Validate file type
    const validTypes = ['image/jpeg', 'image/png', 'image/webp'];
    if (!validTypes.includes(file.type)) {
        showToast('Invalid file type. Please upload JPEG, PNG, or WebP images.', 'error');
        return;
    }

    // Validate file size (30MB)
    const maxSize = 30 * 1024 * 1024;
    if (file.size > maxSize) {
        showToast('File too large. Maximum size is 30MB.', 'error');
        return;
    }

    uploadFile(file);
}

async function uploadFile(file) {
    showSection('loading');

    const formData = new FormData();
    formData.append('file', file);

    try {
        const response = await fetch('/api/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.error || 'Upload failed');
        }

        const data = await response.json();
        currentFileId = data.file_id;
        currentMetadata = data.metadata;

        displayMetadata(data);
        showSection('metadata');
        showToast('Image uploaded successfully!', 'success');

    } catch (error) {
        console.error('Upload error:', error);
        showToast(error.message || 'Failed to upload image', 'error');
        showSection('upload');
    }
}

// ===== Metadata Display =====
function displayMetadata(data) {
    // Set preview image
    previewImage.src = data.preview_url;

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
        privacy_risk: '⚠️ Privacy Risk Data',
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
            const error = await response.json();
            throw new Error(error.error || 'Failed to remove metadata');
        }

        // Download the cleaned file
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `cleaned_${fileName.textContent}`;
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

function resetApp() {
    currentFileId = null;
    currentMetadata = null;
    fileInput.value = '';
    showSection('upload');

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

// ===== Event Listeners =====

// Upload zone click
uploadZone.addEventListener('click', () => {
    fileInput.click();
});

// File input change
fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    handleFileSelect(file);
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

    const file = e.dataTransfer.files[0];
    handleFileSelect(file);
});

// Back button
backButton.addEventListener('click', resetApp);

// Cancel button
cancelBtn.addEventListener('click', resetApp);

// Remove all button
removeAllBtn.addEventListener('click', removeMetadata);

// Prevent default drag behavior on document
document.addEventListener('dragover', (e) => e.preventDefault());
document.addEventListener('drop', (e) => e.preventDefault());

// ===== Initialize =====
console.log('Metadata Wipe initialized');
showToast('Welcome! Upload an image to get started.', 'info');
