"""
Tests for Reasoning Engine

Tests the core reasoning loop with mocked dependencies:
- High score results don't trigger hops
- Low score results trigger query refinement
- Max hops enforced
- Context accumulates across hops
"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from services.reasoning_engine import ReasoningEngine, ReasoningResult
from services.supermemory_client import Chunk, Memory, SearchResult


@pytest.fixture
def mock_supermemory():
    """Create a mocked Supermemory client."""
    return MagicMock()


@pytest.fixture
def mock_onerouter():
    """Create a mocked OneRouter client."""
    return MagicMock()


@pytest.fixture
def engine(mock_supermemory, mock_onerouter):
    """Create reasoning engine with mocked dependencies."""
    return ReasoningEngine(
        supermemory=mock_supermemory,
        onerouter=mock_onerouter,
        similarity_threshold=0.75,
        max_hops=3,
    )


class TestHighScoreNoHop:
    """Test that high-score results don't trigger refinement hops."""
    
    @pytest.mark.asyncio
    async def test_high_score_no_hop(self, engine, mock_supermemory, mock_onerouter):
        """Score = 0.85 should proceed directly to synthesis (0 hops)."""
        # Mock intent classification as QUESTION
        mock_onerouter.classify_intent = AsyncMock(return_value="QUESTION")
        
        # Mock high-score search result
        mock_supermemory.parallel_search = AsyncMock(return_value=SearchResult(
            chunks=[Chunk(content="Nike founded 1964", score=0.85, is_relevant=True, document_id="d1")],
            memories=[Memory(content="Nike HQ Beaverton", score=0.80, memory_id="m1")],
            max_score=0.85,
        ))
        
        # Mock synthesis
        mock_onerouter.synthesize_response = AsyncMock(return_value="Nike was founded in 1964.")
        
        result = await engine.process_query(
            query="When was Nike founded?",
            brand_id="nike",
            brand_soul="You are an inspiring brand."
        )
        
        # Should not call refine_query at all
        mock_onerouter.refine_query.assert_not_called()
        
        # Should call synthesis exactly once
        mock_onerouter.synthesize_response.assert_called_once()
        
        # Result should indicate 0 hops
        assert result.hops_taken == 0
        assert result.final_max_score == 0.85


class TestLowScoreTriggersHop:
    """Test that low-score results trigger query refinement."""
    
    @pytest.mark.asyncio
    async def test_low_score_triggers_hop(self, engine, mock_supermemory, mock_onerouter):
        """Score = 0.50 should trigger a refinement hop."""
        mock_onerouter.classify_intent = AsyncMock(return_value="QUESTION")
        
        # First search: low score
        # Second search: high score
        mock_supermemory.parallel_search = AsyncMock(side_effect=[
            SearchResult(
                chunks=[Chunk(content="Partial info", score=0.50, is_relevant=False, document_id="d1")],
                memories=[],
                max_score=0.50,
            ),
            SearchResult(
                chunks=[Chunk(content="Nike founded 1964", score=0.90, is_relevant=True, document_id="d2")],
                memories=[],
                max_score=0.90,
            ),
        ])
        
        # Mock query refinement
        mock_onerouter.refine_query = AsyncMock(return_value="Nike founding year history")
        mock_onerouter.synthesize_response = AsyncMock(return_value="Nike was founded in 1964.")
        
        result = await engine.process_query(
            query="When was Nike founded?",
            brand_id="nike",
            brand_soul="You are an inspiring brand."
        )
        
        # Should have called refine_query once (after first low-score result)
        assert mock_onerouter.refine_query.call_count == 1
        
        # Should have done 1 hop
        assert result.hops_taken == 1
        
        # Final max score should be from second search
        assert result.final_max_score == 0.90


class TestMaxHopsEnforced:
    """Test that the loop exits after max hops regardless of score."""
    
    @pytest.mark.asyncio
    async def test_max_hops_enforced(self, engine, mock_supermemory, mock_onerouter):
        """Loop should exit after 3 hops even if score stays low."""
        mock_onerouter.classify_intent = AsyncMock(return_value="QUESTION")
        
        # All searches return low scores
        mock_supermemory.parallel_search = AsyncMock(return_value=SearchResult(
            chunks=[Chunk(content="Low relevance", score=0.40, is_relevant=False, document_id="d1")],
            memories=[],
            max_score=0.40,
        ))
        
        mock_onerouter.refine_query = AsyncMock(return_value="refined query")
        mock_onerouter.synthesize_response = AsyncMock(return_value="I don't have enough information.")
        
        result = await engine.process_query(
            query="Obscure question?",
            brand_id="nike",
            brand_soul="You are an inspiring brand."
        )
        
        # Should have searched 3 times (initial + 2 refinement hops)
        assert mock_supermemory.parallel_search.call_count == 3
        
        # Should have refined 2 times (after hop 0 and hop 1, not after hop 2)
        assert mock_onerouter.refine_query.call_count == 2
        
        # hops_taken tracks refinement calls
        assert result.hops_taken == 2
        
        # Should still synthesize a response
        mock_onerouter.synthesize_response.assert_called_once()


class TestContextAccumulates:
    """Test that chunks from all hops are preserved."""
    
    @pytest.mark.asyncio
    async def test_context_accumulates(self, engine, mock_supermemory, mock_onerouter):
        """Chunks from all hops should be included in final context."""
        mock_onerouter.classify_intent = AsyncMock(return_value="QUESTION")
        
        # Two searches with different chunks
        mock_supermemory.parallel_search = AsyncMock(side_effect=[
            SearchResult(
                chunks=[Chunk(content="Chunk from hop 1", score=0.50, is_relevant=True, document_id="d1")],
                memories=[Memory(content="Memory from hop 1", score=0.55, memory_id="m1")],
                max_score=0.55,
            ),
            SearchResult(
                chunks=[Chunk(content="Chunk from hop 2", score=0.80, is_relevant=True, document_id="d2")],
                memories=[Memory(content="Memory from hop 2", score=0.85, memory_id="m2")],
                max_score=0.85,
            ),
        ])
        
        mock_onerouter.refine_query = AsyncMock(return_value="refined query")
        mock_onerouter.synthesize_response = AsyncMock(return_value="Combined answer")
        
        result = await engine.process_query(
            query="Complex question?",
            brand_id="nike",
            brand_soul="You are an inspiring brand."
        )
        
        # Check that synthesize was called with context containing chunks from both hops
        call_args = mock_onerouter.synthesize_response.call_args
        context = call_args[1]["context"]
        
        assert "Chunk from hop 1" in context
        assert "Chunk from hop 2" in context
        assert "Memory from hop 1" in context
        assert "Memory from hop 2" in context
        
        # Check totals
        assert result.total_chunks_retrieved == 2
        assert result.total_memories_retrieved == 2


class TestGreetingBypass:
    """Test that greetings skip retrieval entirely."""
    
    @pytest.mark.asyncio
    async def test_greeting_skips_retrieval(self, engine, mock_supermemory, mock_onerouter):
        """Greetings should not trigger any search."""
        mock_onerouter.classify_intent = AsyncMock(return_value="GREETING")
        mock_onerouter.respond_to_greeting = AsyncMock(return_value="Hello! How can I help?")
        
        result = await engine.process_query(
            query="Hi there!",
            brand_id="nike",
            brand_soul="You are an inspiring brand."
        )
        
        # Should NOT call parallel_search
        mock_supermemory.parallel_search.assert_not_called()
        
        # Should call respond_to_greeting
        mock_onerouter.respond_to_greeting.assert_called_once()
        
        # Result should show no retrieval
        assert result.hops_taken == 0
        assert result.total_chunks_retrieved == 0
        assert result.total_memories_retrieved == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
