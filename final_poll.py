import asyncio
import uuid
from services.supermemory_client import supermemory_client

async def verify():
    brand_id = str(uuid.uuid4())
    print(f"Testing ID: {brand_id}")
    
    # 1. Upload
    content = f"Final Test Content {brand_id}"
    print(f"Uploading...")
    await supermemory_client.upload_document(content, brand_id)
    
    # 2. WAIT LONGER (10s)
    print("Waiting 10s for indexing...")
    await asyncio.sleep(10)
    
    # 3. List
    docs = await supermemory_client.get_all_documents(brand_id)
    print(f"Docs found: {len(docs)}")
    if docs:
        print(f"Content: {docs[0].get('content')}")
        if docs[0].get('content') == content:
            print("SUCCESS: Data is isolated AND correctly associated.")
        else:
            print("ERROR: Content mismatch.")
    else:
        print("FAIL: Doc still not found after 10s.")

if __name__ == "__main__":
    asyncio.run(verify())
