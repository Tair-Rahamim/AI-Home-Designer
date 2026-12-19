import os
from repository import ChromaDBRepository
from service import FurnitureService

def main():
    # Get the directory of the current script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    print("Initializing ChromaDB Repository...")
    # Instantiate the repository
    repository = ChromaDBRepository(db_path=os.path.join(script_dir, "chroma_db"), collection_name="ikea_furniture")
    
    print("Initializing Furniture Service...")
    # Inject repository into the service layer
    service = FurnitureService(repository)
    
    csv_file_path = os.path.join(script_dir, "catalog.csv")
    
    if not os.path.exists(csv_file_path):
        print(f"Error: {csv_file_path} not found in the current directory.")
        return
        
    print(f"Loading data from {csv_file_path} into ChromaDB...")
    try:
        service.load_catalog(csv_file_path)
        print("Data loaded successfully!")
    except Exception as e:
        print(f"An error occurred while loading data: {e}")
        return
        
    # Quick sanity check / validation
    print("\n--- Testing search functionality ---")
    query = "comfortable sofa"
    print(f"Searching for: '{query}'")
    results = service.search_furniture(query=query, limit=3)
    
    if results:
        for idx, item in enumerate(results, 1):
            print(f"{idx}. [{item.ID}] {item.Name} ({item.Category}) - ${item.Price}")
            print(f"   {item.Description[:100]}...")
    else:
        print("No results found or database is empty.")

if __name__ == "__main__":
    main()
