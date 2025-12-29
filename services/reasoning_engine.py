"""
Reasoning Engine

The core reasoning loop that orchestrates retrieval and synthesis.
Implements score-based hop logic for iterative query refinement.
"""

import asyncio
from typing import List, Optional
from dataclasses import dataclass

from config import (
    SIMILARITY_THRESHOLD,
    MAX_HOPS,
)
from services.supermemory_client import (
    SupermemoryClient,
    supermemory_client,
    Chunk,
    Memory,
    SearchResult,
)
from services.onerouter_client import (
    OneRouterClient,
    onerouter_client,
)


@dataclass
class ReasoningResult:
    """Result from the reasoning engine."""
    response: str
    hops_taken: int
    final_max_score: float
    total_chunks_retrieved: int
    total_memories_retrieved: int


class ReasoningEngine:
    """
    The core reasoning loop that processes user queries.
    
    Pipeline:
    1. Classify intent (greeting vs question)
    2. If question: parallel retrieval from Supermemory
    3. Check max score against threshold
    4. If score < threshold: refine query and loop (max 3 hops)
    5. Synthesize final response with accumulated context
    """
    
    def __init__(
        self,
        supermemory: Optional[SupermemoryClient] = None,
        onerouter: Optional[OneRouterClient] = None,
        similarity_threshold: float = SIMILARITY_THRESHOLD,
        max_hops: int = MAX_HOPS,
    ):
        self.supermemory = supermemory or supermemory_client
        self.onerouter = onerouter or onerouter_client
        self.similarity_threshold = similarity_threshold
        self.max_hops = max_hops
    
    def _format_context(self, chunks: List[Chunk], memories: List[Memory]) -> str:
        """Format retrieved chunks and memories into context string."""
        context_parts = []
        
        # Add memories first (distilled facts)
        if memories:
            context_parts.append("## Key Facts")
            for mem in memories:
                context_parts.append(f"- {mem.content}")
        
        # Add chunks (narrative context)
        if chunks:
            context_parts.append("\n## Detailed Context")
            for chunk in chunks:
                context_parts.append(f"- {chunk.content}")
        
        return "\n".join(context_parts) if context_parts else "(No relevant information found)"
    
    def _get_content_for_refinement(self, chunks: List[Chunk], memories: List[Memory]) -> List[str]:
        """Extract content strings for query refinement."""
        contents = []
        contents.extend([m.content for m in memories])
        contents.extend([c.content for c in chunks])
        return contents
    
    async def process_query(
        self,
        query: str,
        brand_id: str,
        brand_soul: str,
    ) -> ReasoningResult:
        """
        Process a user query through the reasoning loop.
        
        Args:
            query: The user's question
            brand_id: Brand identifier for containerTag
            brand_soul: The brand's personality/tone
            
        Returns:
            ReasoningResult with response and metadata
        """
        # Step 1: Classify intent
        intent = await self.onerouter.classify_intent(query)
        print(f"\n[Reasoning] Intent classified as: {intent}")
        
        # Handle greetings without retrieval
        if intent == "GREETING":
            print("[Reasoning] Bypassing retrieval for greeting.")
            response = await self.onerouter.respond_to_greeting(brand_soul, query)
            return ReasoningResult(
                response=response,
                hops_taken=0,
                final_max_score=1.0,  # Perfect "match" for greeting
                total_chunks_retrieved=0,
                total_memories_retrieved=0,
            )
        
        # Step 2-4: Reasoning loop for questions
        accumulated_chunks: List[Chunk] = []
        accumulated_memories: List[Memory] = []
        current_query = query
        hops_taken = 0
        max_score = 0.0
        
        for hop in range(self.max_hops):
            print(f"[Reasoning] Hop {hop+1}/{self.max_hops}: Searching for '{current_query}'")
            
            # Parallel retrieval
            search_result = await self.supermemory.parallel_search(
                query=current_query,
                brand_id=brand_id,
            )
            
            # Accumulate results (don't discard between hops)
            accumulated_chunks.extend(search_result.chunks)
            accumulated_memories.extend(search_result.memories)
            
            # Update max score
            max_score = max(max_score, search_result.max_score)
            print(f"[Reasoning] Search results: Max Score={search_result.max_score:.2f} (Chunks={len(search_result.chunks)}, Memories={len(search_result.memories)})")
            
            # Check threshold
            if search_result.max_score >= self.similarity_threshold:
                print(f"[Reasoning] Threshold {self.similarity_threshold} met. Stopping hops.")
                break  # Sufficient context found
            
            # If not last hop, refine query
            if hop < self.max_hops - 1:
                print("[Reasoning] Score below threshold. Refining query...")
                partial_results = self._get_content_for_refinement(
                    search_result.chunks,
                    search_result.memories,
                )
                current_query = await self.onerouter.refine_query(
                    original_query=query,
                    max_score=search_result.max_score,
                    partial_results=partial_results,
                )
                print(f"[Reasoning] Refined query: '{current_query}'")
                hops_taken += 1
            else:
                print("[Reasoning] Max hops reached.")
        
        # Deduplicate by content (in case same chunk appears in multiple hops)
        seen_chunks = set()
        unique_chunks = []
        for chunk in accumulated_chunks:
            if chunk.content not in seen_chunks:
                seen_chunks.add(chunk.content)
                unique_chunks.append(chunk)
        
        seen_memories = set()
        unique_memories = []
        for mem in accumulated_memories:
            if mem.content not in seen_memories:
                seen_memories.add(mem.content)
                unique_memories.append(mem)
        
        # Sort by score (highest first)
        unique_chunks.sort(key=lambda c: c.score, reverse=True)
        unique_memories.sort(key=lambda m: m.score, reverse=True)
        
        # Step 5: Synthesize response
        context = self._format_context(unique_chunks, unique_memories)
        response = await self.onerouter.synthesize_response(
            brand_soul=brand_soul,
            context=context,
            question=query,
        )
        
        return ReasoningResult(
            response=response,
            hops_taken=hops_taken,
            final_max_score=max_score,
            total_chunks_retrieved=len(unique_chunks),
            total_memories_retrieved=len(unique_memories),
        )
    
    async def process_with_full_pipeline(
        self,
        message: str,
        brand_id: str,
        brand_soul: str,
    ) -> ReasoningResult:
        """
        Alias for process_query for clarity in API layer.
        This is the main entry point for the reasoning engine.
        """
        return await self.process_query(message, brand_id, brand_soul)


# Module-level instance for convenience
reasoning_engine = ReasoningEngine()
