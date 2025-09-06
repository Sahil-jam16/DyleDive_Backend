import firebase_admin
from firebase_admin import credentials, firestore, storage
from slugify import slugify
import os
from dotenv import load_dotenv

load_dotenv() # Load environment variables from .env file

# --- CONFIGURATION ---
# Path to your Firebase service account key

CRED_PATH = os.getenv("FIREBASE_CRED_PATH") # Ensure this variable is set in your .env file

# IMPORTANT: Replace with your Storage Bucket URL from the Firebase console
STORAGE_BUCKET = "your-project-id.appspot.com" 

# Name of your Firestore collection
COLLECTION_NAME = "products"

# --- INITIALIZE FIREBASE ---
try:
    cred = credentials.Certificate(CRED_PATH)
    firebase_admin.initialize_app(cred, {'storageBucket': STORAGE_BUCKET})
    db = firestore.client()
    bucket = storage.bucket()
    print("✅ Firebase initialized successfully.")
except Exception as e:
    print(f"❌ Could not initialize Firebase. Error: {e}")
    exit()

# --- MAIN SCRIPT ---
def main():
    """
    Fetches all products from Firestore, finds their local image,
    uploads it to Firebase Storage, and updates the Firestore document
    with the new public image URL.
    """
    # 1. Fetch all documents from the products collection
    print(f"\n▶️ Fetching all products from the '{COLLECTION_NAME}' collection...")
    products_ref = db.collection(COLLECTION_NAME)
    all_docs = list(products_ref.stream()) # Get all documents at once
    total_docs = len(all_docs)
    print(f"   Found {total_docs} products to process.")

    # 2. Loop through each document
    for index, doc in enumerate(all_docs):
        product = doc.to_dict()
        product_name = product.get('product_name')
        product_type = product.get('productType') # e.g., 'Rings', 'Pendants'
        
        print(f"\n--- [{index + 1}/{total_docs}] Processing: {product_name} ---")

        # 3. Check if the image URL already exists to avoid re-uploading
        if 'firebaseImageUrl' in product and product['firebaseImageUrl']:
            print("   = Image URL already exists. Skipping.")
            continue

        # 4. Construct the path to the local image file
        if not all([product_name, product_type]):
            print("   - Warning: Product is missing a name or type. Skipping.")
            continue
            
        # This creates the filename (e.g., 'the-aaseeyah-ring.png')
        image_filename = slugify(product_name) + ".jpg" # Assuming .jpg, adjust if you have other extensions
        # This creates the full local path (e.g., 'Rings/images/the-aaseeyah-ring.png')
        local_image_path = os.path.join(product_type, "images", image_filename)

        # 5. Check if the local file exists
        if not os.path.exists(local_image_path):
            print(f"   - Warning: Local image not found at '{local_image_path}'. Skipping.")
            continue
        
        print(f"   Found local file: {local_image_path}")

        # 6. Upload the image to Firebase Storage
        try:
            # Define where the image will be stored in the cloud
            blob = bucket.blob(f"product_images/{image_filename}")
            
            print(f"   + Uploading {image_filename}...")
            blob.upload_from_filename(local_image_path)
            
            # Make the image publicly accessible
            blob.make_public()
            
            # 7. Update the Firestore document with the new public URL
            doc.reference.update({'firebaseImageUrl': blob.public_url})
            print(f"   ✅ Updated Firestore with URL: {blob.public_url}")

        except Exception as e:
            print(f"   ❌ An error occurred during upload/update for {product_name}. Error: {e}")

    print(f"\n{'='*20} PROCESS COMPLETE {'='*20}")

if __name__ == "__main__":
    main()