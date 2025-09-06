from pydantic import BaseModel
from typing import List, Optional

# Defines the structure of items received from the app's quiz
class LikedItem(BaseModel):
    product_name: str
    occasion: List[str]
    designStyle: List[str]
    stoneType: List[str]
    metalType: List[str]

# Defines the overall quiz result payload
class QuizResult(BaseModel):
    liked_items: List[LikedItem]
    disliked_items: List[LikedItem]

# Defines the structure of a single recommendation sent back to the app
class Recommendation(BaseModel):
    product_name: str
    reason: str
    firebaseImageUrl: Optional[str] = None # Use Optional for fields that might not exist
    product_url: str

# Defines the final response object
class RecommendationResponse(BaseModel):
    recommendations: List[Recommendation]