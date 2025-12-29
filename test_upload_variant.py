import asyncio
import uuid
import httpx
from config import SUPERMEMORY_API_KEY, SUPERMEMORY_BASE_URL, DEFAULT_CONTAINER_TAG_PREFIX

# Manual script to bypass client wrapper for raw API testing
async def test_variant():
    brand_id = str(uuid.uuid4())
    tag = f"{DEFAULT_CONTAINER_TAG_PREFIX}{brand_id}"
    print(f"Testing Tag: {tag}")
    
    headers = {
        "Authorization": f"Bearer {SUPERMEMORY_API_KEY}",
        "Content-Type": "application/json",
    }
    
    # 1. Try Upload with containerTags (PLURAL)
    print("1. Uploading with containerTags (plural)...")
    payload = {
        "content": "Plural Tag Content",
        "containerTags": [tag] 
    }
    
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(f"{SUPERMEMORY_BASE_URL}/v3/documents", json=payload, headers=headers)
            print(f"   Response: {resp.status_code} {resp.text}")
        except Exception as e:
            print(f"   Error: {e}")

    await asyncio.sleep(2)

    # 2. Try List with containerTags (PLURAL)
    print("2. Listing with containerTags (plural)...")
    list_payload = {
        "containerTags": [tag],
        "limit": 10
    }
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{SUPERMEMORY_BASE_URL}/v3/documents/list", json=list_payload, headers=headers)
        print(f"   Response: {resp.status_code} {resp.text}")
        
    # 3. Try Upload with containerTag (SINGULAR) - Control
    print("3. Uploading with containerTag (singular)...")
    payload_singular = {
        "content": "Singular Tag Content",
        "containerTag": tag
    }
    async with httpx.AsyncClient() as client:
        await client.post(f"{SUPERMEMORY_BASE_URL}/v3/documents", json=payload_singular, headers=headers)

    await asyncio.sleep(2)

    # 4. Try List with containerTags (PLURAL) again
    print("4. Listing with containerTags (plural) again...")
    async with httpx.AsyncClient() as client:
        resp = await client.post(f"{SUPERMEMORY_BASE_URL}/v3/documents/list", json=list_payload, headers=headers)
        docs = resp.json().get("memories", [])
        print(f"   Docs found: {len(docs)}")
        for d in docs:
            print(f"   - {d.get('content')}")

if __name__ == "__main__":
    asyncio.run(test_variant())
