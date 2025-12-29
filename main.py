"""
Brand Brain - FastAPI Application

Main API endpoints for the Brand Brain system.
"""

import re
from typing import Dict
from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware

from models.schemas import (
    BrandCreate,
    BrandResponse,
    BrandInfo,
    DocumentUploadText,
    DocumentResponse,
    ChatRequest,
    ChatResponse,
    FinalizeResponse,
)
from services.supermemory_client import supermemory_client
from services.onerouter_client import onerouter_client
from services.reasoning_engine import reasoning_engine
from config import DEFAULT_CONTAINER_TAG_PREFIX


# =============================================================================
# Application Setup
# =============================================================================

app = FastAPI(
    title="Brand Brain API",
    description="A cognitive brand memory system powered by Supermemory and OneRouter",
    version="1.0.0",
)

# CORS for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# In-Memory Brand Store (simple MVP - replace with DB later)
# =============================================================================

brands_store: Dict[str, dict] = {}


def sanitize_brand_id(name: str) -> str:
    """Convert brand name to a safe ID."""
    # Lowercase, replace spaces with hyphens, remove special chars
    brand_id = name.lower().strip()
    brand_id = re.sub(r'\s+', '-', brand_id)
    brand_id = re.sub(r'[^a-z0-9\-]', '', brand_id)
    return brand_id


# =============================================================================
# Brand Endpoints
# =============================================================================

@app.post("/brands", response_model=BrandResponse)
async def create_brand(request: BrandCreate):
    """Create a new brand container."""
    brand_id = sanitize_brand_id(request.name)
    
    if brand_id in brands_store:
        raise HTTPException(status_code=400, detail="Brand already exists")
    
    container_tag = f"{DEFAULT_CONTAINER_TAG_PREFIX}{brand_id}"
    
    brands_store[brand_id] = {
        "id": brand_id,
        "name": request.name,
        "container_tag": container_tag,
        "soul": None,
        "document_count": 0,
        "is_finalized": False,
    }
    
    return BrandResponse(
        id=brand_id,
        container_tag=container_tag,
        name=request.name,
    )


@app.get("/brands/{brand_id}", response_model=BrandInfo)
async def get_brand(brand_id: str):
    """Get brand information including soul."""
    if brand_id not in brands_store:
        raise HTTPException(status_code=404, detail="Brand not found")
    
    brand = brands_store[brand_id]
    return BrandInfo(**brand)


# =============================================================================
# Document Endpoints
# =============================================================================

@app.post("/brands/{brand_id}/documents", response_model=DocumentResponse)
async def upload_document_text(brand_id: str, request: DocumentUploadText):
    """Upload a text document to a brand's knowledge base."""
    if brand_id not in brands_store:
        raise HTTPException(status_code=404, detail="Brand not found")
    
    if brands_store[brand_id]["is_finalized"]:
        raise HTTPException(status_code=400, detail="Brand is finalized. Cannot add more documents.")
    
    try:
        result = await supermemory_client.upload_document(
            content=request.content,
            brand_id=brand_id,
            metadata=request.metadata,
        )
        
        brands_store[brand_id]["document_count"] += 1
        
        return DocumentResponse(
            id=result.get("id", "unknown"),
            status=result.get("status", "processing"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@app.post("/brands/{brand_id}/documents/file", response_model=DocumentResponse)
async def upload_document_file(
    brand_id: str,
    file: UploadFile = File(...),
):
    """Upload a file (PDF, image) to a brand's knowledge base."""
    if brand_id not in brands_store:
        raise HTTPException(status_code=404, detail="Brand not found")
    
    if brands_store[brand_id]["is_finalized"]:
        raise HTTPException(status_code=400, detail="Brand is finalized. Cannot add more documents.")
    
    try:
        file_bytes = await file.read()
        result = await supermemory_client.upload_file(
            file_bytes=file_bytes,
            filename=file.filename or "uploaded_file",
            brand_id=brand_id,
        )
        
        brands_store[brand_id]["document_count"] += 1
        
        return DocumentResponse(
            id=result.get("id", "unknown"),
            status=result.get("status", "processing"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


# =============================================================================
# Finalization Endpoint
# =============================================================================

@app.post("/brands/{brand_id}/finalize", response_model=FinalizeResponse)
async def finalize_brand(brand_id: str):
    """Generate the brand soul from uploaded documents."""
    if brand_id not in brands_store:
        raise HTTPException(status_code=404, detail="Brand not found")
    
    brand = brands_store[brand_id]
    
    if brand["document_count"] == 0:
        raise HTTPException(status_code=400, detail="No documents uploaded. Upload at least one document first.")
    
    try:
        # Get all documents
        documents = await supermemory_client.get_all_documents(brand_id)
        
        # Extract content from documents
        doc_contents = []
        for doc in documents:
            content = doc.get("content", "")
            if content:
                doc_contents.append(content)
        
        if not doc_contents:
            raise HTTPException(status_code=400, detail="No document content found. Documents may still be processing.")
        
        # Generate brand soul
        brand_soul = await onerouter_client.generate_brand_soul(doc_contents)
        
        # Update brand store
        brands_store[brand_id]["soul"] = brand_soul
        brands_store[brand_id]["is_finalized"] = True
        
        return FinalizeResponse(
            success=True,
            brand_soul=brand_soul,
            documents_processed=len(doc_contents),
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Finalization failed: {str(e)}")


# =============================================================================
# Chat Endpoint
# =============================================================================

@app.post("/brands/{brand_id}/chat", response_model=ChatResponse)
async def chat_with_brand(brand_id: str, request: ChatRequest):
    """Chat with a brand's brain."""
    if brand_id not in brands_store:
        raise HTTPException(status_code=404, detail="Brand not found")
    
    brand = brands_store[brand_id]
    
    if not brand["is_finalized"] or not brand["soul"]:
        raise HTTPException(status_code=400, detail="Brand is not finalized. Call /finalize first.")
    
    try:
        result = await reasoning_engine.process_query(
            query=request.message,
            brand_id=brand_id,
            brand_soul=brand["soul"],
        )
        
        return ChatResponse(
            response=result.response,
            hops_taken=result.hops_taken,
            max_score=result.final_max_score,
            chunks_used=result.total_chunks_retrieved,
            memories_used=result.total_memories_retrieved,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat failed: {str(e)}")


# =============================================================================
# Soul Regeneration Endpoint (for after adding new docs post-finalize)
# =============================================================================

@app.post("/brands/{brand_id}/regenerate-soul", response_model=FinalizeResponse)
async def regenerate_soul(brand_id: str):
    """Regenerate the brand soul (use if documents were added after finalization)."""
    if brand_id not in brands_store:
        raise HTTPException(status_code=404, detail="Brand not found")
    
    # Temporarily unfinalize to allow regeneration
    brands_store[brand_id]["is_finalized"] = False
    
    # Reuse finalize logic
    return await finalize_brand(brand_id)


# =============================================================================
# Health Check
# =============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "brand-brain"}
