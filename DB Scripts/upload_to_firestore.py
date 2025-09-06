import pandas as pd
from google.cloud import firestore
from google.oauth2 import service_account
import os
import ast

# --- CONFIGURATION ---
# Path to your Firebase service account key file
CRED_PATH = "dyla-diva-style-quiz-app-firebase-adminsdk-fbsvc-24c35336a3.json"

# The name for your collection in Firestore
COLLECTION_NAME = "Jewellery Products"

# List of the category folders to process
CATEGORY_FOLDERS = ["Pendants", "Rings", "Necklaces", "Earrings"]

# --- INITIALIZE FIRESTORE ---
try:
    credentials = service_account.Credentials.from_service_account_file(CRED_PATH)
    db = firestore.Client(credentials=credentials)
    print("✅ Firebase initialized successfully.")
except Exception as e:
    print(f"❌ Could not initialize Firebase. Error: {e}")
    print("   Please ensure 'serviceAccountKey.json' is in the correct folder.")
    exit()

# --- MAIN SCRIPT ---
def main():
    """
    Combines cleaned data from all category folders, adds a 'productType' field,
    and uploads everything to a single Firestore collection.
    """
    all_products = []
    
    print("\n▶️ Starting data combination process...")
    for folder in CATEGORY_FOLDERS:
        input_csv = os.path.join(folder, f"{folder.lower()}_final_cleaned_data.csv")
        try:
            df = pd.read_csv(input_csv)
            print(f"   Reading {len(df)} products from '{input_csv}'...")
            
            # --- IMPORTANT: Add the productType field ---
            df['productType'] = folder
            
            # Convert string representations of lists back into actual lists
            tag_columns = ['occasion', 'designStyle', 'stoneType', 'metalType']
            for col in tag_columns:
                if col in df.columns:
                    # Handle cases where a cell might be empty (not a string)
                    df[col] = df[col].apply(lambda x: ast.literal_eval(x) if isinstance(x, str) and x.startswith('[') else [])
            
            all_products.extend(df.to_dict('records'))
            
        except FileNotFoundError:
            print(f"   ⚠️ Warning: File not found at '{input_csv}'. Skipping this category.")

    if not all_products:
        print("\n❌ No data to upload. Exiting.")
        return

    print(f"\n✅ Combined a total of {len(all_products)} products.")
    
    # --- Firestore Upload using a Batch ---
    print("\n▶️ Uploading data to Firestore (this may take a few moments)...")
    try:
        collection_ref = db.collection(COLLECTION_NAME)
        batch = db.batch()
        
        # Firestore can only handle 500 operations per batch, so we chunk it
        for i in range(0, len(all_products), 500):
            chunk = all_products[i:i + 500]
            for product in chunk:
                # Let Firestore generate a unique ID for each document
                doc_ref = collection_ref.document() 
                batch.set(doc_ref, product)
            
            print(f"   Committing batch {i // 500 + 1}...")
            batch.commit()
            
        print(f"✅ Successfully uploaded {len(all_products)} products to the '{COLLECTION_NAME}' collection!")
        
    except Exception as e:
        print(f"❌ An error occurred during Firestore upload: {e}")

if __name__ == "__main__":
    main()