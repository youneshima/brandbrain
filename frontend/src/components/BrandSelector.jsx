import { useState } from 'react';
import { createBrand } from '../api';
import './BrandSelector.css';

function BrandSelector({ currentBrand, onBrandChange }) {
    const [newBrandName, setNewBrandName] = useState('');
    const [creating, setCreating] = useState(false);
    const [error, setError] = useState(null);

    const handleCreate = async (e) => {
        e.preventDefault();
        if (!newBrandName.trim()) return;

        setCreating(true);
        setError(null);
        try {
            const brand = await createBrand(newBrandName);
            onBrandChange(brand);
            setNewBrandName('');
        } catch (err) {
            setError(err.message);
        } finally {
            setCreating(false);
        }
    };

    return (
        <div className="brand-selector">
            {currentBrand ? (
                <div className="current-brand">
                    <span className="brand-icon">
                        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M20.59 13.41l-7.17 7.17a2 2 0 0 1-2.83 0L2 12V2h10l8.59 8.59a2 2 0 0 1 0 2.82z"></path><line x1="7" y1="7" x2="7.01" y2="7"></line></svg>
                    </span>
                    <div className="brand-info">
                        <strong>{currentBrand.name}</strong>
                        <small>ID: {currentBrand.id}</small>
                    </div>
                    <button
                        className="change-brand-btn"
                        onClick={() => onBrandChange(null)}
                    >
                        Change
                    </button>
                </div>
            ) : (
                <form onSubmit={handleCreate} className="create-brand-form">
                    <input
                        type="text"
                        value={newBrandName}
                        onChange={(e) => setNewBrandName(e.target.value)}
                        placeholder="Enter brand name..."
                        disabled={creating}
                    />
                    <button type="submit" disabled={creating || !newBrandName.trim()}>
                        {creating ? 'Creating...' : 'Create Brand'}
                    </button>
                </form>
            )}
            {error && <p className="error">{error}</p>}
        </div>
    );
}

export default BrandSelector;
