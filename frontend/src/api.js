/**
 * API Client for Brand Brain Backend
 */

const API_BASE_URL = 'http://localhost:8000';

/**
 * Create a new brand
 */
export async function createBrand(name) {
    const response = await fetch(`${API_BASE_URL}/brands`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
    });
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to create brand');
    }
    return response.json();
}

/**
 * Get brand information
 */
export async function getBrand(brandId) {
    const response = await fetch(`${API_BASE_URL}/brands/${brandId}`);
    if (!response.ok) {
        if (response.status === 404) return null;
        throw new Error('Failed to get brand');
    }
    return response.json();
}

/**
 * Upload a text document
 */
export async function uploadDocument(brandId, content, metadata = null) {
    const response = await fetch(`${API_BASE_URL}/brands/${brandId}/documents`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ content, metadata }),
    });
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to upload document');
    }
    return response.json();
}

/**
 * Upload a file (PDF, image)
 */
export async function uploadFile(brandId, file) {
    const formData = new FormData();
    formData.append('file', file);

    const response = await fetch(`${API_BASE_URL}/brands/${brandId}/documents/file`, {
        method: 'POST',
        body: formData,
    });
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to upload file');
    }
    return response.json();
}

/**
 * Finalize brand (generate soul)
 */
export async function finalizeBrand(brandId) {
    const response = await fetch(`${API_BASE_URL}/brands/${brandId}/finalize`, {
        method: 'POST',
    });
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to finalize brand');
    }
    return response.json();
}

/**
 * Chat with brand
 */
export async function chatWithBrand(brandId, message) {
    const response = await fetch(`${API_BASE_URL}/brands/${brandId}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
    });
    if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Chat failed');
    }
    return response.json();
}
