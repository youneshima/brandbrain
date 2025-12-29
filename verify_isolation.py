import asyncio
import uuid
from services.supermemory_client import supermemory_client

async def verify():
    # 1. Generate fresh ID
    brand_id = str(uuid.uuid4())
    print(f"--- 1. Testing Isolation for Brand: {brand_id} ---")
    
    # 2. Check leaks (List Documents)
    print("Checking for existing docs (should be 0)...")
    docs = await supermemory_client.get_all_documents(brand_id)
    print(f"Docs found: {len(docs)}")
    
    if len(docs) > 0:
        print("FAIL: Leaked documents found!")
        print(f"First leaked doc: {docs[0].get('content', '')[:50]}")
        return # Exit early if list is still broken
    else:
        print("PASS: Clean slate confirmed.")

    # 3. Upload unique content
    unique_content = f"Unique secret: {brand_id}"
    print(f"Uploading unique content: '{unique_content}'...")
    await supermemory_client.upload_document(unique_content, brand_id)
    
    print("Waiting 2s for indexing...")
    await asyncio.sleep(2)
    
    # 4. Verify List (Should be 1)
    docs_after = await supermemory_client.get_all_documents(brand_id)
    print(f"Docs found after upload: {len(docs_after)}")
    
    if len(docs_after) == 1 and docs_after[0].get("content") == unique_content:
        print("PASS: Upload correct and isolated.")
    else:
        print(f"FAIL: Expected 1 doc with correct content. Got {len(docs_after)}.")
        if docs_after: print(f"Content: {docs_after[0].get('content', '')}")

    # 5. Verify Search (Should find it, and ONLY it)
    print("\n--- 2. Testing Search Isolation ---")
    print(f"Searching for 'secret' in brand {brand_id}...")
    
    # Search v3 chunks via client
    chunks = await supermemory_client.search_documents("secret", brand_id)
    print(f"Chunks found: {len(chunks)}")
    
    leaked_chunks = [c for c in chunks if unique_content not in c.content]
    
    if len(chunks) == 0:
        print("WARN: Search returned nothing (might be indexing lag).")
    elif leaked_chunks:
        print(f"FAIL: Search leaked {len(leaked_chunks)} chunks from other brands!")
        print(f"Leaked example: {leaked_chunks[0].content[:50]}")
    else:
        print("PASS: Search returned only relevant content.")

if __name__ == "__main__":
    asyncio.run(verify())
