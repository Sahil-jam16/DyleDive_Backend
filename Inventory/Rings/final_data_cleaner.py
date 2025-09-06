import pandas as pd
import ast
import os

# --- 1. MASTER CONFIGURATION ---

# List of all possible category folders the script can process
CATEGORIES = ["Pendants", "Rings", "Necklaces", "Earrings"]

# Keyword dictionaries (in waterfall order where applicable)
METAL_KEYWORDS = ["White Gold", "Rose Gold", "Gold", "Platinum"]
STONE_KEYWORDS = ["Diamond and Gemstone", "Diamond", "Ruby", "Emerald", "Sapphire", "Pearl", "Gemstone"]
DESIGN_KEYWORDS = ["Floral", "Hearts", "Religious", "Modern", "Classic", "Fashion", "Fusion", "Enamel", "Cocktail"]
OCCASION_KEYWORDS = ["Workwear", "Officewear", "Everyday", "Party", "Festive", "Vacation", "Romance", "Engagement", "Wedding"]


# --- 2. CORE LOGIC FUNCTION ---

def clean_category_data(category_name):
    """
    Reads the fully enriched dataset for a specific category, appends missing tags,
    applies business logic, and saves the final cleaned file.
    """
    print(f"\n{'='*10} Processing Category: {category_name.upper()} {'='*10}")
    
    script_dir = os.path.dirname(__file__)
    # Dynamically set the input and output paths based on the chosen category
    input_csv = os.path.join(script_dir, category_name, f"{category_name.lower()}_fully_enriched.csv") 
    output_csv = os.path.join(script_dir, category_name, f"{category_name.lower()}_final_cleaned_data.csv")

    try:
        df = pd.read_csv(input_csv)
        print(f"✅ Successfully loaded '{input_csv}' with {len(df)} products.")
    except FileNotFoundError:
        print(f"❌ Error: Input file '{input_csv}' not found. Please make sure the master scraper has been run for this category.")
        return

    # The rest of this function contains the cleaning logic from the previous script
    tag_columns = ['occasion', 'designStyle', 'stoneType', 'metalType']
    for col in tag_columns:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: ast.literal_eval(x) if isinstance(x, str) and x.startswith('[') else [])

    update_counts = {col: 0 for col in tag_columns}
    everyday_rule_count = 0
    party_fashion_rule_count = 0

    def enrich_tags_from_all_text(row):
        nonlocal everyday_rule_count, party_fashion_rule_count
        search_space = (str(row['short_description']) + ' ' + str(row['tags'])).lower()
        
        for col, keywords in [('occasion', OCCASION_KEYWORDS), ('designStyle', DESIGN_KEYWORDS), ('stoneType', STONE_KEYWORDS)]:
            initial_count = len(row[col])
            for keyword in keywords:
                if keyword.lower() in search_space and keyword not in row[col]:
                    row[col].append(keyword)
            if len(row[col]) > initial_count:
                update_counts[col] += 1

        metal_col = 'metalType'
        initial_metal_count = len(row[metal_col])
        has_specific_gold = any(sg in row[metal_col] for sg in ["White Gold", "Rose Gold"])
        if not has_specific_gold:
            for specific_metal in ["White Gold", "Rose Gold"]:
                if specific_metal.lower() in search_space and specific_metal not in row[metal_col]:
                    row[metal_col].append(specific_metal)
                    has_specific_gold = True
        if not has_specific_gold and "gold" in search_space and "Gold" not in row[metal_col]:
            row[metal_col].append("Gold")
        if "platinum" in search_space and "Platinum" not in row[metal_col]:
            row[metal_col].append("Platinum")
        if len(row[metal_col]) > initial_metal_count:
            update_counts[metal_col] += 1

        is_empty_occasion = not row['occasion']
        is_special_design = any(style in row['designStyle'] for style in ["Religious", "Fashion"])
        if (is_empty_occasion or is_special_design) and "Everyday" not in row['occasion']:
            row['occasion'].append("Everyday")
            everyday_rule_count += 1
            
        if "Party" in row['occasion'] and "Fashion" not in row['designStyle']:
            row['designStyle'].append("Fashion")
            party_fashion_rule_count += 1
        
        return row

    print("\n▶️ Applying cleaning logic and business rules...")
    df = df.apply(enrich_tags_from_all_text, axis=1)
    
    print("\n--- Update Summary ---")
    for category, count in update_counts.items():
        print(f"   Updated/appended tags for {count} products in '{category}'")
    print(f"   Applied 'Everyday' rule to {everyday_rule_count} products.")
    print(f"   Applied 'Party -> Fashion' rule to {party_fashion_rule_count} products.")
    
    for col in tag_columns:
        if col in df.columns:
            df[col] = df[col].astype(str)

    df.to_csv(output_csv, index=False)
    print(f"\n✅ All done! Final cleaned data for {category_name} saved to '{output_csv}'.")


# --- 3. MAIN EXECUTION WITH CLI MENU ---
if __name__ == "__main__":
    while True:
        print("\n--- Final Data Cleaner Menu ---")
        
        # Create a dynamic list of choices
        choices = {}
        for i, category in enumerate(CATEGORIES, 1):
            choices[str(i)] = category
            print(f"  {i}: Clean '{category}' Data")
        
        print("  0: Exit")
        
        user_choice = input("Enter your choice: ")
        
        if user_choice == "0":
            print("Exiting.")
            break
        
        elif user_choice in choices:
            selected_category = choices[user_choice]
            clean_category_data(selected_category)
        else:
            print("❌ Invalid choice. Please try again.")