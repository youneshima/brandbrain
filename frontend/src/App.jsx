import { useState } from 'react';
import BrandSelector from './components/BrandSelector';
import UploadPanel from './components/UploadPanel';
import ChatInterface from './components/ChatInterface';
import { finalizeBrand, getBrand } from './api';
import './App.css';

function App() {
  const [brand, setBrand] = useState(null);
  const [brandInfo, setBrandInfo] = useState(null);
  const [finalizing, setFinalizing] = useState(false);
  const [error, setError] = useState(null);

  const handleBrandChange = async (newBrand) => {
    setBrand(newBrand);
    setBrandInfo(null);
    setError(null);

    if (newBrand) {
      // Fetch full brand info
      const info = await getBrand(newBrand.id);
      setBrandInfo(info);
    }
  };

  const handleFinalize = async () => {
    if (!brand) return;

    setFinalizing(true);
    setError(null);
    try {
      const result = await finalizeBrand(brand.id);
      // Refresh brand info
      const info = await getBrand(brand.id);
      setBrandInfo(info);
      alert(`Brand finalized! Soul generated from ${result.documents_processed} documents.`);
    } catch (err) {
      setError(err.message);
    } finally {
      setFinalizing(false);
    }
  };

  const handleUploadComplete = async () => {
    if (brand) {
      const info = await getBrand(brand.id);
      setBrandInfo(info);
    }
  };

  const isFinalized = brandInfo?.is_finalized;

  return (
    <div className="app">
      <header className="app-header">
        <h1>🧠 Brand Brain</h1>
        <p>Upload your brand knowledge, then chat with it.</p>
      </header>

      <main className="app-main">
        <BrandSelector
          currentBrand={brand}
          onBrandChange={handleBrandChange}
        />

        {brand && (
          <>
            <div className="brand-status">
              <div className="status-info">
                <span>📚 Documents: {brandInfo?.document_count || 0}</span>
                <span>
                  {isFinalized
                    ? '✅ Brand Finalized'
                    : '⏳ Not Finalized'}
                </span>
              </div>

              {!isFinalized && (
                <button
                  className="finalize-btn"
                  onClick={handleFinalize}
                  disabled={finalizing || (brandInfo?.document_count || 0) === 0}
                >
                  {finalizing ? 'Generating Soul...' : '🔮 Finalize Brand'}
                </button>
              )}
            </div>

            {error && <p className="error-banner">{error}</p>}

            <div className="app-grid">
              <div className="upload-section">
                <UploadPanel
                  brandId={brand.id}
                  onUploadComplete={handleUploadComplete}
                  disabled={isFinalized}
                />
              </div>

              <div className="chat-section">
                <ChatInterface
                  brandId={brand.id}
                  brandSoul={brandInfo?.soul}
                  disabled={!isFinalized}
                />
              </div>
            </div>

            {brandInfo?.soul && (
              <div className="soul-preview">
                <h4>🌟 Brand Soul</h4>
                <p>{brandInfo.soul}</p>
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}

export default App;
