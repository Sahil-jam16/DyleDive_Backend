import networkx as nx
from typing import List, Dict
from collections import Counter
from itertools import combinations
# Import our data model from the new models.py file
from models import LikedItem 

def build_taste_graph(liked_items: List[LikedItem], disliked_items: List[LikedItem]) -> nx.Graph:
    """Creates a weighted graph of tag relationships from user choices."""
    G = nx.Graph()
    # Process liked items with a positive weight (+1)
    for item in liked_items:
        tags = item.occasion + item.designStyle + item.stoneType + item.metalType
        for tag1, tag2 in combinations(set(tags), 2):
            if G.has_edge(tag1, tag2):
                G[tag1][tag2]['weight'] += 1
            else:
                G.add_edge(tag1, tag2, weight=1)

    # Process disliked items with a negative weight (-1)
    for item in disliked_items:
        tags = item.occasion + item.designStyle + item.stoneType + item.metalType
        for tag1, tag2 in combinations(set(tags), 2):
            if G.has_edge(tag1, tag2):
                G[tag1][tag2]['weight'] -= 1
            else:
                G.add_edge(tag1, tag2, weight=-1)         
    return G

def summarize_graph_for_llm(graph: nx.Graph) -> (str, List[str]):
    """Converts the graph into a text summary and extracts key tags for filtering."""
    if not graph.nodes:
        return "User has no strong preferences.", []

    node_strengths = {node: 0 for node in graph.nodes}
    for u, v, data in graph.edges(data=True):
        weight = data.get('weight', 0)
        if weight > 0:
            node_strengths[u] += weight
            node_strengths[v] += weight

    sorted_nodes = sorted(node_strengths.items(), key=lambda item: item[1], reverse=True)
    
    summary = f"Key Preferences (most important tags): {[node for node, strength in sorted_nodes[:5]]}\n"
    
    positive_edges = sorted([edge for edge in graph.edges(data=True) if edge[2]['weight'] > 0], key=lambda x: x[2]['weight'], reverse=True)
    summary += "Observed Connections (strongest positive relationships):\n"
    for u, v, data in positive_edges[:5]:
        summary += f"- Likes '{u}' combined with '{v}' (Strength: {data['weight']})\n"
        
    negative_edges = sorted([edge for edge in graph.edges(data=True) if edge[2]['weight'] < 0], key=lambda x: x[2]['weight'])
    if negative_edges:
        summary += "Observed Aversions (strongest negative relationships):\n"
        for u, v, data in negative_edges[:5]:
            summary += f"- Dislikes '{u}' combined with '{v}' (Strength: {data['weight']})\n"

    key_tags_for_filtering = [node for node, strength in sorted_nodes[:3] if strength > 0]
    return summary, key_tags_for_filtering

def format_candidate_products(products: List[Dict]) -> str:
    """Formats a list of products into a simple string for the LLM prompt."""
    formatted_string = "Here is a list of available products:\n"
    for i, product in enumerate(products, 1):
        tags = product.get('occasion', []) + product.get('designStyle', []) + product.get('stoneType', []) + product.get('metalType', [])
        tags_str = ", ".join(filter(None, tags))
        formatted_string += f"{i}. Product Name: '{product['product_name']}', Tags: [{tags_str}]\n"
    return formatted_string