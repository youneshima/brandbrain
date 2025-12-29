"""
End-to-End Integration Test

Tests the full Brand Brain flow with mocked external APIs.
This verifies that all components work together correctly.
"""

import asyncio
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient

# Mock the external clients before importing main
import sys


class MockSupermemoryClient:
    """Mock Supermemory client for E2E testing."""
    
    async def upload_document(self, content, brand_id, metadata=None, custom_id=None):
        return {"id": f"doc_{brand_id}_1", "status": "processed"}
    
    async def upload_file(self, file_bytes, filename, brand_id):
        return {"id": f"file_{brand_id}_1", "status": "processed"}
    
    async def get_all_documents(self, brand_id, include_content=True):
        return [
            {"content": "TestBrand was founded in 2020. Our mission is quality."},
            {"content": "We serve customers worldwide with excellence."},
        ]
    
    async def parallel_search(self, query, brand_id, limit=10):
        from services.supermemory_client import SearchResult, Chunk, Memory
        
        # Return high-score results to avoid hopping
        return SearchResult(
            chunks=[
                Chunk(content="TestBrand was founded in 2020.", score=0.90, is_relevant=True, document_id="d1"),
            ],
            memories=[
                Memory(content="TestBrand mission is quality.", score=0.85, memory_id="m1"),
            ],
            max_score=0.90,
        )


class MockOneRouterClient:
    """Mock OneRouter client for E2E testing."""
    
    async def chat(self, messages, model=None, temperature=None, max_tokens=None):
        return "Mock LLM response"
    
    async def generate_brand_soul(self, documents):
        return "You are TestBrand, a company founded in 2020 with a mission of quality. Your tone is professional yet approachable."
    
    async def classify_intent(self, message):
        if any(word in message.lower() for word in ['hi', 'hello', 'hey']):
            return "GREETING"
        return "QUESTION"
    
    async def respond_to_greeting(self, brand_soul, message):
        return "Hello! Welcome to TestBrand. How can I assist you today?"
    
    async def refine_query(self, original_query, max_score, partial_results):
        return f"refined: {original_query}"
    
    async def synthesize_response(self, brand_soul, context, question):
        return f"Based on our brand knowledge: TestBrand was founded in 2020 and our mission is quality."


# Patch the clients before importing main
@pytest.fixture
def mock_clients():
    with patch('services.supermemory_client.supermemory_client', MockSupermemoryClient()), \
         patch('services.onerouter_client.onerouter_client', MockOneRouterClient()), \
         patch('main.supermemory_client', MockSupermemoryClient()), \
         patch('main.onerouter_client', MockOneRouterClient()):
        yield


@pytest.fixture
def client(mock_clients):
    from main import app
    return TestClient(app)


class TestE2EFlow:
    """Full end-to-end flow tests."""
    
    def test_health_check(self, client):
        """✓ Health check works."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        print("✓ Health check passed")
    
    def test_create_brand(self, client):
        """✓ Brand creation works."""
        response = client.post("/brands", json={"name": "E2E Test Brand"})
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "e2e-test-brand"
        assert data["container_tag"] == "brand:e2e-test-brand"
        print("✓ Brand created")
        return data["id"]
    
    def test_upload_document(self, client):
        """✓ Document upload works."""
        # Create brand first
        client.post("/brands", json={"name": "Upload Test"})
        
        response = client.post(
            "/brands/upload-test/documents",
            json={"content": "This is test content."}
        )
        assert response.status_code == 200
        assert "id" in response.json()
        print("✓ Document uploaded")
    
    def test_finalize_brand(self, client):
        """✓ Brand finalization generates soul."""
        # Create and upload
        client.post("/brands", json={"name": "Finalize Test"})
        client.post(
            "/brands/finalize-test/documents",
            json={"content": "Test content for soul generation."}
        )
        
        response = client.post("/brands/finalize-test/finalize")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "brand_soul" in data
        assert len(data["brand_soul"]) > 0
        print("✓ Soul generated")
    
    def test_chat_after_finalize(self, client):
        """✓ Chat works after finalization."""
        # Full flow
        client.post("/brands", json={"name": "Chat Test"})
        client.post(
            "/brands/chat-test/documents",
            json={"content": "Chat Test was founded in 2020."}
        )
        client.post("/brands/chat-test/finalize")
        
        response = client.post(
            "/brands/chat-test/chat",
            json={"message": "When was this brand founded?"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert "hops_taken" in data
        print(f"✓ Chat response received (hops: {data['hops_taken']})")
    
    def test_chat_greeting_bypass(self, client):
        """✓ Greetings skip retrieval."""
        # Full flow
        client.post("/brands", json={"name": "Greeting Test"})
        client.post(
            "/brands/greeting-test/documents",
            json={"content": "Greeting Test brand content."}
        )
        client.post("/brands/greeting-test/finalize")
        
        response = client.post(
            "/brands/greeting-test/chat",
            json={"message": "Hello!"}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["hops_taken"] == 0  # No hops for greeting
        assert data["chunks_used"] == 0  # No retrieval
        print("✓ Greeting bypassed retrieval correctly")


class TestErrorHandling:
    """Error handling tests."""
    
    def test_chat_before_finalize_fails(self, client):
        """Chat should fail if brand not finalized."""
        client.post("/brands", json={"name": "Error Test"})
        
        response = client.post(
            "/brands/error-test/chat",
            json={"message": "Hello"}
        )
        assert response.status_code == 400
        print("✓ Chat correctly blocked before finalization")
    
    def test_finalize_without_docs_fails(self, client):
        """Finalize should fail without documents."""
        client.post("/brands", json={"name": "No Docs Test"})
        
        response = client.post("/brands/no-docs-test/finalize")
        assert response.status_code == 400
        print("✓ Finalize correctly blocked without documents")


def run_e2e_tests():
    """Run E2E tests and print results."""
    print("\n" + "="*50)
    print("Running End-to-End Integration Tests")
    print("="*50 + "\n")
    
    # Run with pytest
    result = pytest.main([__file__, "-v", "--tb=short"])
    
    if result == 0:
        print("\n" + "="*50)
        print("✓ All E2E tests passed!")
        print("="*50)
    else:
        print("\n" + "="*50)
        print("✗ Some tests failed")
        print("="*50)
    
    return result


if __name__ == "__main__":
    run_e2e_tests()
