"""
Pydantic Schemas

Request and response models for the FastAPI endpoints.
"""

from pydantic import BaseModel, Field
from typing import Optional, List


# =============================================================================
# Brand Schemas
# =============================================================================

class BrandCreate(BaseModel):
    """Request to create a new brand."""
    name: str = Field(..., min_length=1, max_length=100, description="Brand name")


class BrandResponse(BaseModel):
    """Response after creating a brand."""
    id: str = Field(..., description="Brand ID (lowercase, sanitized)")
    container_tag: str = Field(..., description="Supermemory container tag")
    name: str = Field(..., description="Original brand name")


class BrandInfo(BaseModel):
    """Full brand information including soul."""
    id: str
    name: str
    container_tag: str
    soul: Optional[str] = None
    document_count: int = 0
    is_finalized: bool = False


# =============================================================================
# Document Schemas
# =============================================================================

class DocumentUploadText(BaseModel):
    """Request to upload a text document."""
    content: str = Field(..., min_length=1, description="Text content or URL")
    metadata: Optional[dict] = Field(default=None, description="Optional metadata")


class DocumentResponse(BaseModel):
    """Response after uploading a document."""
    id: str = Field(..., description="Document ID from Supermemory")
    status: str = Field(..., description="Processing status")


# =============================================================================
# Chat Schemas
# =============================================================================

class ChatRequest(BaseModel):
    """Request for chatting with a brand."""
    message: str = Field(..., min_length=1, description="User message")


class ChatResponse(BaseModel):
    """Response from the brand brain."""
    response: str = Field(..., description="Brand's response")
    hops_taken: int = Field(..., description="Number of refinement hops taken")
    max_score: float = Field(..., description="Maximum similarity score achieved")
    chunks_used: int = Field(..., description="Number of chunks in context")
    memories_used: int = Field(..., description="Number of memories in context")


# =============================================================================
# Finalization Schema
# =============================================================================

class FinalizeResponse(BaseModel):
    """Response after finalizing a brand (generating soul)."""
    success: bool
    brand_soul: str = Field(..., description="Generated brand soul")
    documents_processed: int
