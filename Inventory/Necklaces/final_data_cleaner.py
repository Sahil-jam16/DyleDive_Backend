import pandas as pd
import ast
import os

# --- CONFIGURATION ---
# IMPORTANT: Place this script inside a category folder (e.g., 'pendants/')
# and update the INPUT_CSV name to match the file you want to clean.

script_dir = os.path.dirname(__file__)
INPUT_CSV = os.path.join(script_dir, "necklaces_fully_enriched.csv") 
OUTPUT_CSV = os.path.join(script_dir, "necklaces_final_cleaned_data.csv")

# --- KEYWORD DICTIONARIES (in waterfall order where applicable) ---
METAL_KEYWORDS = ["White Gold", "Rose Gold", "Gold", "Platinum"]
STONE_KEYWORDS = ["Diamond and Gemstone", "Diamond", "Ruby", "Emerald", "Sapphire", "Pearl", "Gemstone"]
DESIGN_KEYWORDS = ["Floral", "Hearts", "Religious", "Modern", "Classic", "Fashion", "Fusion", "Enamel", "Cocktail"]
OCCASION_KEYWORDS = ["Workwear", "Officewear", "Everyday", "Party", "Festive", "Vacation", "Romance", "Engagement", "Wedding"]


# --- MAIN SCRIPT ---
def main():
    """
    Reads a fully enriched dataset, appends missing tags, and then applies
    the special 'Everyday' occasion rule.
    """
    try:
        df = pd.read_csv(INPUT_CSV)
        print(f"✅ Successfully loaded '{INPUT_CSV}' with {len(df)} products.")
    except FileNotFoundError:
        print(f"❌ Error: Input file '{INPUT_CSV}' not found. Please check the filename and location.")
        return

    tag_columns = ['occasion', 'designStyle', 'stoneType', 'metalType']
    for col in tag_columns:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: ast.literal_eval(x) if isinstance(x, str) and x.startswith('[') else [])

    update_counts = {col: 0 for col in tag_columns}
    everyday_rule_count = 0

    def enrich_tags_from_all_text(row):
        nonlocal everyday_rule_count
        search_space = (str(row['short_description']) + ' ' + str(row['tags'])).lower()
        
        # --- Appending logic for Occasion, Design, and Stone ---
        for col, keywords in [('occasion', OCCASION_KEYWORDS), ('designStyle', DESIGN_KEYWORDS), ('stoneType', STONE_KEYWORDS)]:
            initial_count = len(row[col])
            for keyword in keywords:
                if keyword.lower() in search_space and keyword not in row[col]:
                    row[col].append(keyword)
            if len(row[col]) > initial_count:
                update_counts[col] += 1

        # --- Special Waterfall Logic for Metal ---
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

        # --- NEW LOGIC: Apply the special 'Everyday' occasion rule ---
        is_empty_occasion = not row['occasion']
        is_special_design = any(style in row['designStyle'] for style in ["Religious", "Fashion"])
        
        if (is_empty_occasion or is_special_design) and "Everyday" not in row['occasion']:
            row['occasion'].append("Everyday")
            everyday_rule_count += 1
        # --- END OF NEW LOGIC ---

        return row

    print("\n▶️ Appending all possible missing tags...")
    df = df.apply(enrich_tags_from_all_text, axis=1)
    
    print("\n--- Update Summary ---")
    for category, count in update_counts.items():
        print(f"   Updated/appended tags for {count} products in '{category}'")
    print(f"   Applied 'Everyday' rule to {everyday_rule_count} products.")
    
    # Convert list columns back to strings for saving
    for col in tag_columns:
        if col in df.columns:
            df[col] = df[col].astype(str)

    df.to_csv(OUTPUT_CSV, index=False)
    print(f"\n✅ All done! Final cleaned data saved to '{OUTPUT_CSV}'.")

if __name__ == "__main__":
    main()