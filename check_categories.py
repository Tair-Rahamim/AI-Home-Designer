import chromadb
import os

db_path = "c:/Users/Noy/Desktop/Ai Home Designer/AI-Home-Designer/chroma_db"
collection_name = "ikea_furniture"

client = chromadb.PersistentClient(path=db_path)
collection = client.get_collection(name=collection_name)
results = collection.get(limit=100)

categories = set()
for metadata in results['metadatas']:
    categories.add(metadata.get('Category'))

print(f"Categories found: {categories}")
print(f"Sample items: {[m.get('Name') for m in results['metadatas'][:5]]}")
