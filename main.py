import os
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any
from collections import Counter
from itertools import combinations
from dotenv import load_dotenv
import google.generativeai as genai
import networkx as nx
from google.cloud import firestore
from google.oauth2 import service_account
import pandas as pd

# Import from our new modular files
from models import QuizResult, Recommendation, RecommendationResponse
from Graph_Scripts.graph_helper_v2 import build_taste_graph, summarize_graph_for_llm, format_candidate_products

# --- 1. SETUP & CONFIGURATION ---
load_dotenv()
app = FastAPI(title="Dyla Diva Style Quiz API")

# Configure Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("Gemini API key not found. Please set it in your .env file.")
genai.configure(api_key=GEMINI_API_KEY)

# Configure Firebase
try:
    CRED_PATH = os.getenv("FIREBASE_CRED_PATH")
    credentials = service_account.Credentials.from_service_account_file(CRED_PATH)
    db = firestore.Client(credentials=credentials)
    collection = db.collection("Jewellery Products Prod")
    print("✅ Firebase initialized successfully.")
except Exception as e:
    print(f"❌ Could not initialize Firebase. Error: {e}")
    exit()


# --- 2. API ENDPOINTS ---
@app.get("/quiz-items", response_model=List[Dict[str, Any]])
async def get_quiz_items(count: int = 40):
    """Fetches a sample of products for the quiz."""
    docs_query = collection.limit(count)
    docs = docs_query.stream()
    return [doc.to_dict() for doc in docs]


@app.post("/recommendations", response_model=RecommendationResponse)
async def get_recommendations(quiz_result: QuizResult):
    """Implements the full Taste Graph + LLM Interpretation pipeline."""
    if not quiz_result.liked_items:
        raise HTTPException(status_code=400, detail="No liked items provided.")

    # Step 1: Build graph and get summary with enhanced weighting and diversity
    taste_graph = build_taste_graph(quiz_result.liked_items, quiz_result.disliked_items)
    graph_summary, diverse_key_tags = summarize_graph_for_llm(taste_graph, quiz_result.liked_items, quiz_result.disliked_items)
    
    # Step 2: First Gemini call to create a style profile
    model = genai.GenerativeModel('gemini-2.5-flash')  # Keep Flash for speed; switch to Pro if needed
    
    prompt1 = f"""
    Analyze the following user taste graph summary for jewelry preferences.
    Generate a concise, insightful style profile in JSON format.
    Identify 1-2 core 'personas', any 'contradictions', and suggest one 'aspiration'.

    GRAPH SUMMARY:
    {graph_summary}

    REQUIRED OUTPUT (JSON only):
    {{
      "profile_summary": "A short, narrative summary of their style.",
      "personas": ["Persona 1", "Persona 2"],
      "contradictions": ["Description of any conflicting tastes."],
      "aspirations": ["A suggestion for a new style to try."]
    }}
    """
    try:
        response1 = await model.generate_content_async(prompt1)
        style_profile_json = json.loads(response1.text.strip().replace("```json", "").replace("```", ""))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error interpreting style profile with Gemini: {e}")

    # Step 3: Pre-filter candidates from Firestore with diversity and no reuse
    candidates = []
    
    liked_names = [item.product_name for item in quiz_result.liked_items]  # Avoid reuse of liked items
    
    if diverse_key_tags:
        # Query across multiple categories for diversity
        queries = [
            collection.where(filter=firestore.FieldFilter(field, "array_contains_any", diverse_key_tags)).limit(25)
            for field in ['occasion', 'designStyle', 'stoneType', 'metalType']
            if any(tag in sum([getattr(item, field, []) for item in quiz_result.liked_items + quiz_result.disliked_items], []) for tag in diverse_key_tags)
        ]
        for query in queries:
            candidates.extend([doc.to_dict() for doc in query.stream()])

        # Deduplicate and filter out liked items
        candidates = [c for c in {c['product_name']: c for c in candidates}.values() if c['product_name'] not in liked_names]

        # Fallback if too few candidates, still excluding liked items
        if len(candidates) < 20:
            additional_query = collection.limit(100 - len(candidates))
            additional_candidates = [doc.to_dict() for doc in additional_query.stream() if doc.to_dict()['product_name'] not in liked_names]
            candidates.extend(additional_candidates)

    if not candidates:
        raise HTTPException(status_code=404, detail="No candidate products found in Firestore.")

    candidate_products_str = format_candidate_products(candidates)

    # Step 4: Second Gemini call for final selection and reasoning with enhanced rules
    prompt2 = f"""
    You are 'Aura,' an expert AI jewelry stylist with a keen eye for personal taste.

Your task: From the provided candidate products, select exactly 5 diverse recommendations that best match the user's style profile. Prioritize novelty—do NOT select any products the user already liked in the quiz.

USER'S STYLE PROFILE (including personas, contradictions, aspirations, and net preferences from taste graph):
{json.dumps(style_profile_json, indent=2)}

KEY RULES FOR SELECTION:
- Match core personas (e.g., 'Occasion-Driven Purist') and push aspirations (e.g., distinctive high-jewelry) while resolving contradictions (e.g., specific gold tones like rose/white over yellow).
- Incorporate graph insights: Favor items with strong positive tag connections (e.g., 'Diamond-White Gold'); strictly AVOID items with negative or low-net-weight tags (e.g., no 'Yellow Gold', 'Everyday-Fashion' combos if disliked).
- Ensure diversity: Pick from varied occasions, metals, and styles; include 2-3 'core' matches, 1 'bridge' for contradictions, and 1 'aspirational' to gently evolve taste.
- Exclude any product if it closely matches disliked patterns (e.g., multi-occasion gold items).
- Do not reuse products from the user's liked quiz items.

CANDIDATE PRODUCTS (select only from these; ignore if tags conflict with profile):
{candidate_products_str}

FOR EACH RECOMMENDATION:
- Provide a unique, narrative reason (100-150 words): Reference specific liked/disliked tags or items (e.g., "Building on your love for diamonds in the Abhel Ring, but avoiding gold like in the Vyakta Pendant"). Make it delightful, insightful, and trust-building—vary phrasing to feel personal and story-like.
- Label the type: 'core', 'bridge', or 'aspirational'.

REQUIRED OUTPUT (JSON only, no extra text or markdown):
{{
  "recommendations": [
    {{ "product_name": "Exact name from list", "reason": "Your personalized reason.", "type": "core|bridge|aspirational" }}
  ]
}}
    """
    try:
        response2 = await model.generate_content_async(prompt2)
        recommendation_json = json.loads(response2.text.strip().replace("```json", "").replace("```", ""))
        recommended_names = [rec['product_name'] for rec in recommendation_json['recommendations']]
        reasons_map = {rec['product_name']: rec['reason'] for rec in recommendation_json['recommendations']}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating final recommendations with Gemini: {e}")

    # Step 5: Fetch full details and return the final response
    final_recommendations = []
    if recommended_names:
        # Batch "in" query due to Firestore limit (max 10 per query)
        batches = [recommended_names[i:i+10] for i in range(0, len(recommended_names), 10)]
        recommended_products = []
        for batch in batches:
            query = collection.where("product_name", "in", batch)
            recommended_products.extend([doc.to_dict() for doc in query.stream()])
        
        for product in recommended_products:
            final_recommendations.append(Recommendation(
                product_name=product['product_name'],
                reason=reasons_map.get(product['product_name'], "A great match for your style!"),
                firebaseImageUrl=product.get('firebaseImageUrl'),
                product_url=product.get('product_url', '')
            ))

    return RecommendationResponse(recommendations=final_recommendations)

# RECOMMNEDATIONS ENDPOINT - Gemini Recommendation v1 with Prompt2 V2
# @app.post("/recommendations", response_model=RecommendationResponse)
# async def get_recommendations(quiz_result: QuizResult):
#     """Implements the full Taste Graph + LLM Interpretation pipeline."""
#     if not quiz_result.liked_items:
#         raise HTTPException(status_code=400, detail="No liked items provided.")
#     # Step 1: Build graph and get summary
#     taste_graph = build_taste_graph(quiz_result.liked_items, quiz_result.disliked_items)
#     graph_summary, key_tags = summarize_graph_for_llm(taste_graph)
    
#     # Step 2: First Gemini call to create a style profile
#     model = genai.GenerativeModel('gemini-2.5-flash')
#     #model = genai.GenerativeModel('gemini-2.5-pro')
    
#     prompt1 = f"""
#     Analyze the following user taste graph summary for jewelry preferences.
#     Generate a concise, insightful style profile in JSON format.
#     Identify 1-2 core 'personas', any 'contradictions', and suggest one 'aspiration'.

#     GRAPH SUMMARY:
#     {graph_summary}

#     REQUIRED OUTPUT (JSON only):
#     {{
#       "profile_summary": "A short, narrative summary of their style.",
#       "personas": ["Persona 1", "Persona 2"],
#       "contradictions": ["Description of any conflicting tastes."],
#       "aspirations": ["A suggestion for a new style to try."]
#     }}
#     """
#     try:
#         response1 = await model.generate_content_async(prompt1)
#         style_profile_json = json.loads(response1.text.strip().replace("```json", "").replace("```", ""))
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Error interpreting style profile with Gemini: {e}")

#     # Step 3: Pre-filter candidates from Firestore
#     if not key_tags:
#         query = collection.limit(100)
#     else:
#         query = collection.where(filter=firestore.FieldFilter("designStyle", "array_contains_any", key_tags)).limit(50)
    
#     candidate_docs = list(query.stream())
#     if len(candidate_docs) < 20: 
#         candidate_docs.extend(list(collection.where(filter=firestore.FieldFilter("metalType", "array_contains_any", key_tags)).limit(50).stream()))
    
#     candidate_products_str = format_candidate_products([doc.to_dict() for doc in candidate_docs])

#     # Step 4: Second Gemini call for final selection and reasoning
#     # Prompt2 V2 is being used now. To change head to Recommendation Prompts.txt in Code Assests Folder
#     prompt2 = f"""
#     You are 'Aura,' an expert AI jewelry stylist with a keen eye for personal taste.

#         Your task: From the provided candidate products, select exactly 5 diverse recommendations that best match the user's style profile. Prioritize novelty—do NOT select any products the user already liked in the quiz.

#         USER'S STYLE PROFILE (including personas, contradictions, aspirations, and net preferences from taste graph):
#         {json.dumps(style_profile_json, indent=2)}

#         KEY RULES FOR SELECTION:
#         - Match core personas (e.g., 'Occasion-Driven Purist') and push aspirations (e.g., distinctive high-jewelry) while resolving contradictions (e.g., specific gold tones like rose/white over yellow).
#         - Incorporate graph insights: Favor items with strong positive tag connections (e.g., 'Diamond-White Gold'); strictly AVOID items with negative or low-net-weight tags (e.g., no 'Yellow Gold', 'Everyday-Fashion' combos if disliked).
#         - Ensure diversity: Pick from varied occasions, metals, and styles; include 2-3 'core' matches, 1 'bridge' for contradictions, and 1 'aspirational' to gently evolve taste.
#         - Exclude any product if it closely matches disliked patterns (e.g., multi-occasion gold items).
#         - Do not reuse products from the user's liked quiz items.

#         CANDIDATE PRODUCTS (select only from these; ignore if tags conflict with profile):
#         {candidate_products_str}

#         FOR EACH RECOMMENDATION:
#         - Provide a unique, narrative reason (100-150 words): Reference specific liked/disliked tags or items (e.g., "Building on your love for diamonds in the Abhel Ring, but avoiding gold like in the Vyakta Pendant"). Make it delightful, insightful, and trust-building—vary phrasing to feel personal and story-like.
#         - Label the type: 'core', 'bridge', or 'aspirational'.

#         REQUIRED OUTPUT (JSON only, no extra text or markdown):
#         {{
#         "recommendations": [
#             {{ "product_name": "Exact name from list", "reason": "Your personalized reason.", "type": "core|bridge|aspirational" }}
#         ]
#         }}
#     """
#     try:
#         response2 = await model.generate_content_async(prompt2)
#         recommendation_json = json.loads(response2.text.strip().replace("```json", "").replace("```", ""))
#         recommended_names = [rec['product_name'] for rec in recommendation_json['recommendations']]
#         reasons_map = {rec['product_name']: rec['reason'] for rec in recommendation_json['recommendations']}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=f"Error generating final recommendations with Gemini: {e}")

#     # Step 5: Fetch full details and return the final response
#     final_recommendations = []
#     if recommended_names:
#         recommended_products_docs = collection.where("product_name", "in", recommended_names).stream()
#         for product_doc in recommended_products_docs:
#             product = product_doc.to_dict()
#             final_recommendations.append(Recommendation(
#                 product_name=product['product_name'],
#                 reason=reasons_map.get(product['product_name'], "A great match for your style!"),
#                 firebaseImageUrl=product.get('firebaseImageUrl'),
#                 product_url=product.get('product_url', '')
#             ))

#     return RecommendationResponse(recommendations=final_recommendations)