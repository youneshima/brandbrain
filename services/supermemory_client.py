"""
Supermemory API Client

Handles all interactions with Supermemory API for document storage and retrieval.
- v3 endpoints: Documents and chunks (raw text segments)
- v4 endpoints: Memories (distilled facts)
"""

import httpx
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from config import (
    SUPERMEMORY_API_KEY,
    SUPERMEMORY_BASE_URL,
    DEFAULT_CONTAINER_TAG_PREFIX,
    SEARCH_LIMIT,
)


@dataclass
class Chunk:
    """Represents a text chunk from v3 search."""
    content: str
    score: float
    is_relevant: bool
    document_id: str
    position: int = 0


@dataclass
class Memory:
    """Represents a memory entry from v4 search."""
    content: str
    score: float
    memory_id: str


@dataclass
class SearchResult:
    """Combined search result from v3 and v4."""
    chunks: List[Chunk]
    memories: List[Memory]
    max_score: float


class SupermemoryClient:
    """Client for Supermemory API interactions."""
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or SUPERMEMORY_API_KEY
        self.base_url = base_url or SUPERMEMORY_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
    
    def _get_container_tag(self, brand_id: str) -> str:
        """Generate container tag from brand ID."""
        return f"{DEFAULT_CONTAINER_TAG_PREFIX}{brand_id}"
    
    async def upload_document(
        self,
        content: str,
        brand_id: str,
        metadata: Optional[Dict[str, Any]] = None,
        custom_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Upload a text document to Supermemory.
        
        Args:
            content: The text content or URL to upload
            brand_id: Brand identifier for containerTag
            metadata: Optional metadata dictionary
            custom_id: Optional custom identifier
            
        Returns:
            Response dict with 'id' and 'status'
        """
        container_tag = self._get_container_tag(brand_id)
        
        payload = {
            "content": content,
            "containerTag": container_tag,
        }
        
        if metadata:
            payload["metadata"] = metadata
        if custom_id:
            payload["customId"] = custom_id
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v3/documents",
                headers=self.headers,
                json=payload,
                timeout=30.0,
            )
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                # Include response body in error message for debugging
                error_detail = response.text
                print(f"Supermemory API Error: {error_detail}")  # Log to console
                raise Exception(f"Client error '{e.response.status_code} {e.response.reason_phrase}' - Details: {error_detail}") from e
            return response.json()
    
    async def upload_file(
        self,
        file_bytes: bytes,
        filename: str,
        brand_id: str,
    ) -> Dict[str, Any]:
        """
        Upload a file (PDF, image, etc.) to Supermemory.
        
        Args:
            file_bytes: Raw file bytes
            filename: Original filename
            brand_id: Brand identifier for containerTag
            
        Returns:
            Response dict with 'id' and 'status'
        """
        container_tag = self._get_container_tag(brand_id)
        
        # Multipart form data for file upload
        files = {"file": (filename, file_bytes)}
        data = {"containerTag": container_tag}
        
        # Different headers for multipart
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v3/documents/file",
                headers=headers,
                files=files,
                data=data,
                timeout=60.0,  # Longer timeout for file uploads
            )
            response.raise_for_status()
            return response.json()
    
    async def search_documents(
        self,
        query: str,
        brand_id: str,
        limit: int = SEARCH_LIMIT,
        threshold: float = 0.0,
    ) -> List[Chunk]:
        """
        Search documents using v3 API (returns chunks).
        
        Args:
            query: Search query
            brand_id: Brand identifier for containerTags
            limit: Max results to return
            threshold: Minimum similarity score
            
        Returns:
            List of Chunk objects with content and scores
        """
        container_tag = self._get_container_tag(brand_id)
        
        payload = {
            "q": query,
            "containerTags": [container_tag],
            "limit": limit,
            "threshold": threshold,
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v3/search",
                headers=self.headers,
                json=payload,
                timeout=30.0,
            )
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                error_detail = response.text
                print(f"Supermemory API Error (v3/search): {error_detail}")
                raise Exception(f"Client error '{e.response.status_code} {e.response.reason_phrase}' - Details: {error_detail}") from e
            data = response.json()
        
        # Flatten chunks from all documents
        chunks = []
        for result in data.get("results", []):
            doc_id = result.get("documentId", "")
            for chunk_data in result.get("chunks", []):
                chunks.append(Chunk(
                    content=chunk_data.get("content", ""),
                    score=chunk_data.get("score", 0.0),
                    is_relevant=chunk_data.get("isRelevant", False),
                    document_id=doc_id,
                    position=chunk_data.get("position", 0),
                ))
        
        return chunks
    
    async def search_memories(
        self,
        query: str,
        brand_id: str,
        limit: int = SEARCH_LIMIT,
        threshold: float = 0.0,
    ) -> List[Memory]:
        """
        Search memories using v4 API (returns distilled facts).
        
        Args:
            query: Search query
            brand_id: Brand identifier for containerTag
            limit: Max results to return
            threshold: Minimum similarity score
            
        Returns:
            List of Memory objects with content and scores
        """
        container_tag = self._get_container_tag(brand_id)
        
        payload = {
            "q": query,
            "containerTag": container_tag,  # v4 uses singular
            "limit": limit,
            "threshold": threshold,
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v4/search",
                headers=self.headers,
                json=payload,
                timeout=30.0,
            )
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                error_detail = response.text
                print(f"Supermemory API Error (v4/search): {error_detail}")
                raise Exception(f"Client error '{e.response.status_code} {e.response.reason_phrase}' - Details: {error_detail}") from e
            data = response.json()
        
        memories = []
        for result in data.get("results", []):
            memories.append(Memory(
                content=result.get("content", ""),
                score=result.get("score", 0.0),
                memory_id=result.get("id", ""),
            ))
        
        return memories
    
    async def get_all_documents(
        self,
        brand_id: str,
        include_content: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        List all documents for a brand.
        
        Args:
            brand_id: Brand identifier for containerTags
            include_content: Whether to include document content
            
        Returns:
            List of document dictionaries
        """
        container_tag = self._get_container_tag(brand_id)
        
        payload = {
            "containerTags": [container_tag],
            "includeContent": include_content,
            "limit": 100,  # Get all docs for soul generation
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/v3/documents/list",
                headers=self.headers,
                json=payload,
                timeout=30.0,
            )
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as e:
                error_detail = response.text
                print(f"Supermemory API Error (v3/documents/list): {error_detail}")
                raise Exception(f"Client error '{e.response.status_code} {e.response.reason_phrase}' - Details: {error_detail}") from e
            data = response.json()
        
        return data.get("memories", [])  # API returns as "memories" key
    
    async def parallel_search(
        self,
        query: str,
        brand_id: str,
        limit: int = SEARCH_LIMIT,
    ) -> SearchResult:
        """
        Perform parallel search on both v3 (chunks) and v4 (memories).
        
        Args:
            query: Search query
            brand_id: Brand identifier
            limit: Max results per search
            
        Returns:
            SearchResult with combined chunks, memories, and max score
        """
        import asyncio
        
        # Run both searches in parallel
        chunks_task = self.search_documents(query, brand_id, limit)
        memories_task = self.search_memories(query, brand_id, limit)
        
        chunks, memories = await asyncio.gather(chunks_task, memories_task)
        
        # Calculate max score across both result sets
        all_scores = [c.score for c in chunks] + [m.score for m in memories]
        max_score = max(all_scores) if all_scores else 0.0
        
        return SearchResult(
            chunks=chunks,
            memories=memories,
            max_score=max_score,
        )


# Module-level instance for convenience
supermemory_client = SupermemoryClient()
