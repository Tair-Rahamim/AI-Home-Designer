import chromadb
from chromadb.utils import embedding_functions
import os

db_path = "c:/Users/Noy/Desktop/Ai Home Designer/AI-Home-Designer/chroma_db"
collection_name = "ikea_furniture"

if not os.path.exists(db_path):
    print(f"Database path does not exist: {db_path}")
else:
    client = chromadb.PersistentClient(path=db_path)
    try:
        collection = client.get_collection(name=collection_name)
        print(f"Collection '{collection_name}' count: {collection.count()}")
    except Exception as e:
        print(f"Error getting collection: {e}")
