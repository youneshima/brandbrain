import { useState, useCallback } from 'react';
import { uploadDocument, uploadFile } from '../api';
import './UploadPanel.css';

function UploadPanel({ brandId, onUploadComplete, disabled }) {
    const [textContent, setTextContent] = useState('');
    const [uploading, setUploading] = useState(false);
    const [dragActive, setDragActive] = useState(false);
    const [uploadedCount, setUploadedCount] = useState(0);
    const [error, setError] = useState(null);

    const handleTextSubmit = async (e) => {
        e.preventDefault();
        if (!textContent.trim() || !brandId) return;

        setUploading(true);
        setError(null);
        try {
            await uploadDocument(brandId, textContent);
            setTextContent('');
            setUploadedCount(prev => prev + 1);
            if (onUploadComplete) onUploadComplete();
        } catch (err) {
            setError(err.message);
        } finally {
            setUploading(false);
        }
    };

    const handleFileDrop = useCallback(async (e) => {
        e.preventDefault();
        setDragActive(false);

        if (!brandId) return;

        const files = e.dataTransfer?.files || e.target?.files;
        if (!files?.length) return;

        setUploading(true);
        setError(null);

        try {
            for (const file of files) {
                await uploadFile(brandId, file);
                setUploadedCount(prev => prev + 1);
            }
            if (onUploadComplete) onUploadComplete();
        } catch (err) {
            setError(err.message);
        } finally {
            setUploading(false);
        }
    }, [brandId, onUploadComplete]);

    const handleDrag = (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (e.type === 'dragenter' || e.type === 'dragover') {
            setDragActive(true);
        } else if (e.type === 'dragleave') {
            setDragActive(false);
        }
    };

    return (
        <div className={`upload-panel ${disabled ? 'disabled' : ''}`}>
            <h3>
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ marginRight: '8px', verticalAlign: 'text-bottom' }}><path d="M13 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"></path><polyline points="13 2 13 9 20 9"></polyline></svg>
                Upload Documents
            </h3>

            {/* Text Upload */}
            <form onSubmit={handleTextSubmit} className="text-upload">
                <textarea
                    value={textContent}
                    onChange={(e) => setTextContent(e.target.value)}
                    placeholder="Paste brand content here (mission statement, product descriptions, FAQs, etc.)"
                    disabled={disabled || uploading}
                    rows={4}
                />
                <button type="submit" disabled={disabled || uploading || !textContent.trim()}>
                    {uploading ? 'Uploading...' : 'Upload Text'}
                </button>
            </form>

            {/* File Drop Zone */}
            <div
                className={`drop-zone ${dragActive ? 'active' : ''}`}
                onDragEnter={handleDrag}
                onDragOver={handleDrag}
                onDragLeave={handleDrag}
                onDrop={handleFileDrop}
            >
                <input
                    type="file"
                    multiple
                    onChange={handleFileDrop}
                    disabled={disabled || uploading}
                    accept=".pdf,.png,.jpg,.jpeg,.txt,.md"
                />
                <p>
                    {dragActive
                        ? <>
                            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ marginBottom: '0.5rem' }}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
                            <br />Drop files here
                        </>
                        : <>
                            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ marginBottom: '0.5rem' }}><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="17 8 12 3 7 8"></polyline><line x1="12" y1="3" x2="12" y2="15"></line></svg>
                            <br />Drag & drop files here, or click to select
                        </>}
                </p>
                <span className="hint">Supports: PDF, images, text files</span>
            </div>

            {/* Status */}
            {uploadedCount > 0 && (
                <p className="status success">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>
                    {uploadedCount} document(s) uploaded
                </p>
            )}
            {error && <p className="status error">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>
                {error}
            </p>}
        </div>
    );
}

export default UploadPanel;
