import os
import ast
import pandas as pd
from dotenv import load_dotenv
from google.cloud import firestore
from google.oauth2 import service_account

# --- LOAD ENVIRONMENT VARIABLES ---
load_dotenv()

# --- CONFIGURATION ---
CRED_PATH = os.getenv("FIREBASE_CRED_PATH")
if not CRED_PATH:
    print("❌ Critical Error: FIREBASE_CRED_PATH not found in .env file.")
    exit()

OLD_COLLECTION_NAME = "Jewellery Products"
NEW_COLLECTION_NAME = "Jewellery Products Prod" 

# --- INITIALIZE FIRESTORE ---
try:
    credentials = service_account.Credentials.from_service_account_file(CRED_PATH)
    db = firestore.Client(credentials=credentials)
    print("✅ Firebase initialized successfully.")
except Exception as e:
    print(f"❌ Could not initialize Firebase. Error: {e}")
    exit()

# --- MAIN SCRIPT ---
def main():
    """
    Reads all documents from an old collection, cleans them by removing NaN values,
    and writes them to a new collection.
    """
    old_collection_ref = db.collection(OLD_COLLECTION_NAME)
    new_collection_ref = db.collection(NEW_COLLECTION_NAME)
    
    print(f"\n▶️ Fetching all documents from '{OLD_COLLECTION_NAME}'...")
    all_docs = list(old_collection_ref.stream())
    total_docs = len(all_docs)
    
    if total_docs == 0:
        print("   No documents found in the source collection. Exiting.")
        return
        
    print(f"   Found {total_docs} documents to process and clean.")
    
    print("\n▶️ Cleaning data and preparing to upload to new collection...")
    batch = db.batch()
    docs_in_batch = 0
    
    for doc in all_docs:
        product_data = doc.to_dict()
        cleaned_data = {}
        
        # --- THIS IS THE CORRECTED LOGIC ---
        for key, value in product_data.items():
            # First, check if the value is a list or dictionary. If so, keep it.
            if isinstance(value, (list, dict)):
                cleaned_data[key] = value
            # Only apply the isna() check to single (scalar) values.
            elif pd.isna(value):
                cleaned_data[key] = None # Replace NaN with None
            else:
                cleaned_data[key] = value # Keep the original value
        # --- END OF FIX ---
        
        new_doc_ref = new_collection_ref.document()
        batch.set(new_doc_ref, cleaned_data)
        docs_in_batch += 1
        
        if docs_in_batch == 499:
            print(f"   Committing batch of {docs_in_batch} documents...")
            batch.commit()
            batch = db.batch()
            docs_in_batch = 0

    if docs_in_batch > 0:
        print(f"   Committing final batch of {docs_in_batch} documents...")
        batch.commit()

    print(f"\n✅ Successfully migrated {total_docs} cleaned documents to the '{NEW_COLLECTION_NAME}' collection.")

if __name__ == "__main__":
    main()