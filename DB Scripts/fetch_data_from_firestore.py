from google.cloud import firestore
from google.oauth2 import service_account
import os
import pprint # Used for nicely formatting the output
from dotenv import load_dotenv
import pandas as pd


# --- CONFIGURATION ---
# Path to your Firebase service account key file
#CRED_PATH = "dyla-diva-style-quiz-app-firebase-adminsdk-fbsvc-24c35336a3.json"

# --- LOAD ENVIRONMENT VARIABLES ---
load_dotenv() # This will load variables from your .env file

# Get the path from the environment variable we just loaded
CRED_PATH = os.getenv("FIREBASE_CRED_PATH")

# The name of your collection in Firestore
COLLECTION_NAME = "Jewellery Products"


CATEGORIES_TO_FETCH = ["Pendants", "Rings", "Necklaces", "Earrings"]
ITEMS_PER_CATEGORY = 10

# --- INITIALIZE FIRESTORE ---
try:
    credentials = service_account.Credentials.from_service_account_file(CRED_PATH)
    db = firestore.Client(credentials=credentials)
    print("✅ Firebase initialized successfully.")
except Exception as e:
    print(f"❌ Could not initialize Firebase. Error: {e}")
    print(f"   Please ensure '{CRED_PATH}' is in the correct folder.")
    exit()

# --- MAIN SCRIPT ---
def main():
    """
    Connects to Firestore and retrieves a sample of products from each category.
    """
    collection_ref = db.collection(COLLECTION_NAME)
    
    # Loop through each category you want to fetch
    for category in CATEGORIES_TO_FETCH:
        print(f"\n{'='*15} Fetching {ITEMS_PER_CATEGORY} products for: {category.upper()} {'='*15}")
        
        try:
            # --- The Firestore Query ---
            # 1. Start with the 'products' collection.
            # 2. Filter with 'where' to find documents where 'productType' matches the category.
            # 3. Limit the results to the number you want.
            # 4. Use '.stream()' to get the results.
            docs = collection_ref.where("productType", "==", category).limit(ITEMS_PER_CATEGORY).stream()

            # Convert the documents to a list of dictionaries
            product_list = [doc.to_dict() for doc in docs]

            if product_list:
                # Use pprint to print the list in a readable format
                pprint.pprint(product_list)
            else:
                print(f"   No products found for the category: {category}")

        except Exception as e:
            print(f"   ❌ An error occurred while fetching data for {category}: {e}")

if __name__ == "__main__":
    main()