"""
Tests for Supermemory Client

Uses mocked API responses to verify:
- Request format correctness
- Response parsing
- Container tag isolation
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from services.supermemory_client import (
    SupermemoryClient,
    Chunk,
    Memory,
    SearchResult,
)


@pytest.fixture
def client():
    """Create a test client with dummy credentials."""
    return SupermemoryClient(
        api_key="test_api_key",
        base_url="https://api.supermemory.ai"
    )


class TestContainerTag:
    """Tests for container tag generation."""
    
    def test_container_tag_format(self, client):
        """Verify container tag includes brand prefix."""
        tag = client._get_container_tag("nike")
        assert tag == "brand:nike"
    
    def test_container_tag_preserves_case(self, client):
        """Verify container tag preserves brand ID case."""
        tag = client._get_container_tag("NikeOfficial")
        assert tag == "brand:NikeOfficial"


class TestUploadDocument:
    """Tests for document upload functionality."""
    
    @pytest.mark.asyncio
    async def test_upload_text_document_request_format(self, client):
        """Verify upload request has correct structure."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"id": "doc_123", "status": "processing"}
        mock_response.raise_for_status = MagicMock()
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            result = await client.upload_document(
                content="Nike was founded in 1964.",
                brand_id="nike",
                metadata={"source": "wikipedia"}
            )
            
            # Verify the request
            call_args = mock_post.call_args
            assert call_args[0][0] == "https://api.supermemory.ai/v3/documents"
            
            payload = call_args[1]["json"]
            assert payload["content"] == "Nike was founded in 1964."
            assert payload["containerTag"] == "brand:nike"
            assert payload["containerTags"] == ["brand:nike"]
            assert payload["metadata"] == {"source": "wikipedia"}
            
            # Verify response parsing
            assert result["id"] == "doc_123"
            assert result["status"] == "processing"


class TestSearchDocuments:
    """Tests for v3 document search."""
    
    @pytest.mark.asyncio
    async def test_search_returns_chunks(self, client):
        """Verify v3 search response is correctly parsed into Chunks."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "results": [
                {
                    "documentId": "doc_abc",
                    "chunks": [
                        {"content": "Nike was founded in 1964.", "score": 0.92, "isRelevant": True, "position": 0},
                        {"content": "The Nike swoosh was designed by Carolyn Davidson.", "score": 0.78, "isRelevant": True, "position": 1},
                    ]
                },
                {
                    "documentId": "doc_xyz",
                    "chunks": [
                        {"content": "Nike's first shoe was the Cortez.", "score": 0.65, "isRelevant": False, "position": 0},
                    ]
                }
            ]
        }
        mock_response.raise_for_status = MagicMock()
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            chunks = await client.search_documents("Nike history", "nike")
            
            # Verify flattening worked
            assert len(chunks) == 3
            
            # Verify first chunk
            assert chunks[0].content == "Nike was founded in 1964."
            assert chunks[0].score == 0.92
            assert chunks[0].is_relevant == True
            assert chunks[0].document_id == "doc_abc"
            
            # Verify request used correct endpoint and containerTags (plural)
            call_args = mock_post.call_args
            assert call_args[0][0] == "https://api.supermemory.ai/v3/search"
            assert call_args[1]["json"]["containerTags"] == ["brand:nike"]


class TestSearchMemories:
    """Tests for v4 memory search."""
    
    @pytest.mark.asyncio
    async def test_search_returns_memories(self, client):
        """Verify v4 search response is correctly parsed into Memories."""
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "results": [
                {"id": "mem_1", "content": "Nike was founded in 1964 by Phil Knight and Bill Bowerman.", "score": 0.95},
                {"id": "mem_2", "content": "Nike is headquartered in Beaverton, Oregon.", "score": 0.82},
            ]
        }
        mock_response.raise_for_status = MagicMock()
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            memories = await client.search_memories("Nike founding", "nike")
            
            assert len(memories) == 2
            assert memories[0].content == "Nike was founded in 1964 by Phil Knight and Bill Bowerman."
            assert memories[0].score == 0.95
            assert memories[0].memory_id == "mem_1"
            
            # Verify request used containerTag (singular) for v4
            call_args = mock_post.call_args
            assert call_args[0][0] == "https://api.supermemory.ai/v4/search"
            assert call_args[1]["json"]["containerTag"] == "brand:nike"


class TestParallelSearch:
    """Tests for combined parallel search."""
    
    @pytest.mark.asyncio
    async def test_parallel_search_max_score(self, client):
        """Verify max score is computed across both result sets."""
        # Mock both search methods
        client.search_documents = AsyncMock(return_value=[
            Chunk(content="A", score=0.75, is_relevant=True, document_id="d1"),
            Chunk(content="B", score=0.60, is_relevant=False, document_id="d2"),
        ])
        client.search_memories = AsyncMock(return_value=[
            Memory(content="C", score=0.85, memory_id="m1"),
        ])
        
        result = await client.parallel_search("test query", "testbrand")
        
        assert len(result.chunks) == 2
        assert len(result.memories) == 1
        assert result.max_score == 0.85  # Highest score from memories


class TestContainerTagIsolation:
    """Tests for brand isolation via container tags."""
    
    @pytest.mark.asyncio
    async def test_different_brands_different_tags(self, client):
        """Verify different brands get different container tags."""
        mock_response = MagicMock()
        mock_response.json.return_value = {"results": []}
        mock_response.raise_for_status = MagicMock()
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            await client.search_documents("shoes", "nike")
            nike_tag = mock_post.call_args[1]["json"]["containerTags"]
            
            await client.search_documents("shoes", "adidas")
            adidas_tag = mock_post.call_args[1]["json"]["containerTags"]
            
            assert nike_tag == ["brand:nike"]
            assert adidas_tag == ["brand:adidas"]
            assert nike_tag != adidas_tag


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
