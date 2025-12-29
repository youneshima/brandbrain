"""
Brand Brain - Prompt Templates

All LLM prompts are centralized here for easy editing and versioning.
Each prompt is a template string with placeholders for dynamic content.
"""

# =============================================================================
# Brand Soul Generation
# =============================================================================
BRAND_SOUL_GENERATOR = """You are analyzing a brand's complete knowledge base. 
Summarize this brand's identity into a "Brand Soul" that captures:
- Core values and mission
- Tone of voice (formal/casual, technical/simple, inspiring/pragmatic, etc.)
- Key differentiators from competitors
- Target audience and how to speak to them

Documents:
{documents}

Output a concise Brand Soul (2-3 paragraphs) that can serve as a system prompt for a chatbot representing this brand. Write in second person ("You are..." "Your tone is...").
"""

# =============================================================================
# Query Refinement (for low-score hops)
# =============================================================================
QUERY_REFINER = """The user asked: "{original_query}"

The search returned low-confidence results (max score: {max_score:.2f}).

Based on the partial results below, generate a refined search query to find the missing information. Focus on:
- Being more specific about what's missing
- Using different keywords that might exist in the documents
- Breaking down complex queries into simpler terms

Partial results:
{partial_results}

Output only the refined query, nothing else. Keep it under 50 words.
"""

# =============================================================================
# Response Synthesis
# =============================================================================
RESPONSE_SYNTHESIZER = """{brand_soul}

---

You are the voice of this brand. Answer the user's question using ONLY the context provided below.

Rules:
1. Stay in character with the brand's tone and personality
2. If the context contains the answer, provide it confidently
3. If the context is insufficient, say so honestly
4. NEVER make up facts not present in the context
5. Keep responses concise but complete

Context:
{context}

User Question: {question}
"""

# =============================================================================
# Intent Classification
# =============================================================================
INTENT_CLASSIFIER = """Classify this message into one of the following categories:
- GREETING: Casual hello, chitchat, small talk, thanks, goodbye
- QUESTION: Needs knowledge retrieval, asking about the brand/product/service
- UNCLEAR: Cannot determine, gibberish, or off-topic

Message: "{message}"

Output only the category name (GREETING, QUESTION, or UNCLEAR), nothing else.
"""

# =============================================================================
# Greeting Response (no retrieval needed)
# =============================================================================
GREETING_RESPONDER = """{brand_soul}

---

The user sent a casual greeting or small talk message. Respond warmly and briefly while staying in character with the brand's personality.

User message: {message}
"""
