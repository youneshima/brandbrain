"""
OneRouter LLM Client

Handles all LLM interactions via OneRouter API.
Provides high-level methods for brand soul generation, query refinement, 
response synthesis, and intent classification.
"""

import httpx
from typing import Optional, List, Dict, Any

from config import (
    ONEROUTER_API_KEY,
    ONEROUTER_BASE_URL,
    DEFAULT_MODEL,
    REFINEMENT_MODEL,
    DEFAULT_TEMPERATURE,
    REFINEMENT_TEMPERATURE,
)
from prompts import (
    BRAND_SOUL_GENERATOR,
    QUERY_REFINER,
    RESPONSE_SYNTHESIZER,
    INTENT_CLASSIFIER,
    GREETING_RESPONDER,
)


class OneRouterClient:
    """Client for OneRouter LLM API interactions."""
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        self.api_key = api_key or ONEROUTER_API_KEY
        self.base_url = base_url or ONEROUTER_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
    
    async def chat(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        """
        Send a chat completion request to OneRouter.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (defaults to DEFAULT_MODEL)
            temperature: Sampling temperature (defaults to DEFAULT_TEMPERATURE)
            max_tokens: Maximum tokens to generate
            
        Returns:
            The assistant's response content
        """
        payload = {
            "model": model or DEFAULT_MODEL,
            "messages": messages,
            "temperature": temperature if temperature is not None else DEFAULT_TEMPERATURE,
        }
        
        if max_tokens:
            payload["max_tokens"] = max_tokens
        
        # Determine strictness of retry policy based on intent
        # For critical user-facing synthesis, try harder. For invisible refinement, fail faster?
        # For now, uniform policy.
        max_retries = 5  # Increased to handle strict rate limits
        base_delay = 2.0  # start with 2 seconds
        
        import asyncio
        import httpx
        
        async with httpx.AsyncClient() as client:
            # FORCE THROTTLE: Wait 2s before every request to avoid rate limits
            await asyncio.sleep(2.0)
            
            for attempt in range(max_retries + 1):
                try:
                    response = await client.post(
                        f"{self.base_url}/chat/completions",
                        headers=self.headers,
                        json=payload,
                        timeout=60.0,
                    )
                    
                    if response.status_code == 429:
                        if attempt < max_retries:
                            delay = base_delay * (2 ** attempt)  # 2s, 4s, 8s
                            print(f"OneRouter 429 Rate Limit. Retrying in {delay}s... (Attempt {attempt+1}/{max_retries})")
                            await asyncio.sleep(delay)
                            continue
                        else:
                            # Max retries reached, raise error with helpful message
                            raise Exception(f"Rate limit exceeded (429) after {max_retries} retries. Please try again later.")
                    
                    response.raise_for_status()
                    data = response.json()
                    
                    # Extract response content from OpenAI-compatible format
                    return data["choices"][0]["message"]["content"]
                    
                except httpx.HTTPStatusError as e:
                    # Catch 429 if raised by raise_for_status (redundant but safe)
                    if e.response.status_code == 429 and attempt < max_retries:
                        delay = base_delay * (2 ** attempt)
                        print(f"OneRouter 429 Rate Limit (caught). Retrying in {delay}s... (Attempt {attempt+1}/{max_retries})")
                        await asyncio.sleep(delay)
                        continue
                    
                    # Log details for other errors (400, 401, 403, 500)
                    print(f"OneRouter API Error ({e.response.status_code}): {e.response.text}")
                    raise e
                except (httpx.ConnectError, httpx.TimeoutException) as e:
                     if attempt < max_retries:
                        delay = base_delay * (2 ** attempt)
                        print(f"Connection error: {str(e)}. Retrying in {delay}s...")
                        await asyncio.sleep(delay)
                        continue
                     raise e
        
        raise Exception("Failed to get response from OneRouter after retries")
    
    async def generate_brand_soul(self, documents: List[str]) -> str:
        """
        Generate a brand soul from uploaded documents.
        
        Args:
            documents: List of document content strings
            
        Returns:
            Generated brand soul text
        """
        # Combine documents into single string
        combined_docs = "\n\n---\n\n".join(documents)
        
        prompt = BRAND_SOUL_GENERATOR.format(documents=combined_docs)
        
        messages = [
            {"role": "system", "content": "You are an expert brand strategist and copywriter."},
            {"role": "user", "content": prompt},
        ]
        
        return await self.chat(
            messages=messages,
            model=DEFAULT_MODEL,
            temperature=0.7,  # Some creativity for soul generation
        )
    
    async def refine_query(
        self,
        original_query: str,
        max_score: float,
        partial_results: List[str],
    ) -> str:
        """
        Generate a refined search query when results are insufficient.
        
        Args:
            original_query: The original user query
            max_score: The maximum similarity score received
            partial_results: List of chunk/memory contents from failed search
            
        Returns:
            Refined query string
        """
        # Format partial results
        results_text = "\n".join([f"- {r[:200]}..." if len(r) > 200 else f"- {r}" for r in partial_results[:5]])
        
        prompt = QUERY_REFINER.format(
            original_query=original_query,
            max_score=max_score,
            partial_results=results_text or "(No results)",
        )
        
        messages = [
            {"role": "system", "content": "You are a search query optimization expert."},
            {"role": "user", "content": prompt},
        ]
        
        return await self.chat(
            messages=messages,
            model=REFINEMENT_MODEL,  # Cheaper model for refinement
            temperature=REFINEMENT_TEMPERATURE,  # Low temp for focused output
            max_tokens=100,  # Short output needed
        )
    
    async def synthesize_response(
        self,
        brand_soul: str,
        context: str,
        question: str,
    ) -> str:
        """
        Generate the final response using brand soul and retrieved context.
        
        Args:
            brand_soul: The brand's personality/tone instructions
            context: Retrieved and formatted context from search
            question: The original user question
            
        Returns:
            Synthesized response
        """
        prompt = RESPONSE_SYNTHESIZER.format(
            brand_soul=brand_soul,
            context=context,
            question=question,
        )
        
        messages = [
            {"role": "user", "content": prompt},
        ]
        
        return await self.chat(
            messages=messages,
            model=DEFAULT_MODEL,
            temperature=0.7,
        )
    
    async def classify_intent(self, message: str) -> str:
        """
        Classify the user's intent (GREETING, QUESTION, or UNCLEAR).
        
        Args:
            message: The user's message
            
        Returns:
            One of: "GREETING", "QUESTION", "UNCLEAR"
        """
        prompt = INTENT_CLASSIFIER.format(message=message)
        
        messages = [
            {"role": "user", "content": prompt},
        ]
        
        result = await self.chat(
            messages=messages,
            model=REFINEMENT_MODEL,  # Cheaper model for classification
            temperature=0.0,  # Deterministic classification
            max_tokens=20,
        )
        
        # Normalize the response
        result = result.strip().upper()
        if result not in ["GREETING", "QUESTION", "UNCLEAR"]:
            return "QUESTION"  # Default to question if unclear
        return result
    
    async def respond_to_greeting(self, brand_soul: str, message: str) -> str:
        """
        Generate a greeting response without retrieval.
        
        Args:
            brand_soul: The brand's personality/tone instructions
            message: The user's greeting message
            
        Returns:
            Friendly response in brand voice
        """
        prompt = GREETING_RESPONDER.format(
            brand_soul=brand_soul,
            message=message,
        )
        
        messages = [
            {"role": "user", "content": prompt},
        ]
        
        return await self.chat(
            messages=messages,
            model=DEFAULT_MODEL,
            temperature=0.8,  # A bit more warmth for greetings
            max_tokens=150,  # Keep greetings short
        )


# Module-level instance for convenience
onerouter_client = OneRouterClient()
