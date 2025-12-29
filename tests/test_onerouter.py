"""
Tests for OneRouter Client

Uses mocked API responses to verify:
- Request format correctness
- Model selection (gpt-5.2 vs gpt-5-mini)
- Prompt template usage
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import httpx

from services.onerouter_client import OneRouterClient
from config import DEFAULT_MODEL, REFINEMENT_MODEL


@pytest.fixture
def client():
    """Create a test client with dummy credentials."""
    return OneRouterClient(
        api_key="test_api_key",
        base_url="https://llm.onerouter.pro/v1"
    )


def create_mock_response(content: str):
    """Helper to create mock OpenAI-format response."""
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "choices": [
            {"message": {"content": content}}
        ]
    }
    mock_response.raise_for_status = MagicMock()
    return mock_response


class TestChatRequestFormat:
    """Tests for basic chat request format."""
    
    @pytest.mark.asyncio
    async def test_chat_request_headers(self, client):
        """Verify chat request includes correct auth headers."""
        mock_response = create_mock_response("Hello!")
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            await client.chat(
                messages=[{"role": "user", "content": "Hi"}],
            )
            
            call_args = mock_post.call_args
            headers = call_args[1]["headers"]
            assert "Authorization" in headers
            assert headers["Authorization"] == "Bearer test_api_key"
            assert headers["Content-Type"] == "application/json"
    
    @pytest.mark.asyncio
    async def test_chat_request_uses_correct_endpoint(self, client):
        """Verify chat uses /chat/completions endpoint."""
        mock_response = create_mock_response("Hello!")
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            await client.chat(
                messages=[{"role": "user", "content": "Hi"}],
            )
            
            call_args = mock_post.call_args
            assert call_args[0][0] == "https://llm.onerouter.pro/v1/chat/completions"
    
    @pytest.mark.asyncio
    async def test_chat_default_model(self, client):
        """Verify default model is gpt-5.2."""
        mock_response = create_mock_response("Hello!")
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            await client.chat(
                messages=[{"role": "user", "content": "Hi"}],
            )
            
            payload = mock_post.call_args[1]["json"]
            assert payload["model"] == DEFAULT_MODEL


class TestBrandSoulGeneration:
    """Tests for brand soul generation."""
    
    @pytest.mark.asyncio
    async def test_brand_soul_uses_correct_prompt(self, client):
        """Verify brand soul uses BRAND_SOUL_GENERATOR prompt template."""
        mock_response = create_mock_response("You are a bold, innovative brand...")
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            await client.generate_brand_soul([
                "Nike was founded in 1964.",
                "Just Do It is our slogan."
            ])
            
            payload = mock_post.call_args[1]["json"]
            user_message = payload["messages"][1]["content"]
            
            # Check that documents are included
            assert "Nike was founded in 1964." in user_message
            assert "Just Do It is our slogan." in user_message
            # Check that it's using the right prompt structure
            assert "Brand Soul" in user_message
    
    @pytest.mark.asyncio
    async def test_brand_soul_uses_main_model(self, client):
        """Verify brand soul uses the main chatbot model."""
        mock_response = create_mock_response("You are a bold brand...")
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            await client.generate_brand_soul(["Test doc"])
            
            payload = mock_post.call_args[1]["json"]
            assert payload["model"] == DEFAULT_MODEL


class TestModelSelection:
    """Tests for correct model routing."""
    
    @pytest.mark.asyncio
    async def test_refine_query_uses_mini_model(self, client):
        """Verify query refinement uses cheaper gpt-5-mini model."""
        mock_response = create_mock_response("refined query here")
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            await client.refine_query(
                original_query="When was Nike founded?",
                max_score=0.45,
                partial_results=["Some partial info..."]
            )
            
            payload = mock_post.call_args[1]["json"]
            assert payload["model"] == REFINEMENT_MODEL
    
    @pytest.mark.asyncio
    async def test_classify_intent_uses_mini_model(self, client):
        """Verify intent classification uses cheaper model."""
        mock_response = create_mock_response("GREETING")
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            await client.classify_intent("Hello!")
            
            payload = mock_post.call_args[1]["json"]
            assert payload["model"] == REFINEMENT_MODEL
    
    @pytest.mark.asyncio
    async def test_synthesize_uses_main_model(self, client):
        """Verify synthesis uses main chatbot model."""
        mock_response = create_mock_response("Nike was founded in 1964...")
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            await client.synthesize_response(
                brand_soul="You are inspiring...",
                context="Nike was founded in 1964.",
                question="When was Nike founded?"
            )
            
            payload = mock_post.call_args[1]["json"]
            assert payload["model"] == DEFAULT_MODEL


class TestIntentClassification:
    """Tests for intent classification logic."""
    
    @pytest.mark.asyncio
    async def test_classify_normalizes_response(self, client):
        """Verify classification normalizes to uppercase."""
        mock_response = create_mock_response("greeting")  # lowercase
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            result = await client.classify_intent("Hi there!")
            assert result == "GREETING"
    
    @pytest.mark.asyncio
    async def test_classify_defaults_to_question(self, client):
        """Verify unknown responses default to QUESTION."""
        mock_response = create_mock_response("unknown category")
        
        with patch.object(httpx.AsyncClient, 'post', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = mock_response
            
            result = await client.classify_intent("What is life?")
            assert result == "QUESTION"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
