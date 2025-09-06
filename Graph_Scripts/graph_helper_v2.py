import networkx as nx
from typing import List, Dict, Tuple
from collections import Counter
from itertools import combinations
from models import LikedItem  # Assuming this is defined in models.py

def build_taste_graph(liked_items: List[LikedItem], disliked_items: List[LikedItem]) -> nx.Graph:
    """Creates a weighted graph of tag relationships with net weights and a threshold for clarity."""
    G = nx.Graph()
    
    # Process liked items with positive weight (+1)
    for item in liked_items:
        tags = item.occasion + item.designStyle + item.stoneType + item.metalType
        tags = list(set(tags))  # Deduplicate tags within an item
        for tag1, tag2 in combinations(tags, 2):
            if G.has_edge(tag1, tag2):
                G[tag1][tag2].setdefault('pos_weight', 0)
                G[tag1][tag2]['pos_weight'] += 1
            else:
                G.add_edge(tag1, tag2, pos_weight=1, neg_weight=0)

    # Process disliked items with negative weight (-1)
    for item in disliked_items:
        tags = item.occasion + item.designStyle + item.stoneType + item.metalType
        tags = list(set(tags))
        for tag1, tag2 in combinations(tags, 2):
            if G.has_edge(tag1, tag2):
                G[tag1][tag2].setdefault('neg_weight', 0)
                G[tag1][tag2]['neg_weight'] += 1
            else:
                G.add_edge(tag1, tag2, pos_weight=0, neg_weight=1)

    # Calculate net weight and apply threshold (e.g., |net_weight| >= 1 to keep meaningful edges)
    edges_to_remove = []
    for u, v, data in G.edges(data=True):
        net_weight = data.get('pos_weight', 0) - data.get('neg_weight', 0)
        if abs(net_weight) < 1:  # Threshold to filter weak or neutral preferences
            edges_to_remove.append((u, v))
        else:
            data['net_weight'] = net_weight
    G.remove_edges_from(edges_to_remove)

    return G

def summarize_graph_for_llm(graph: nx.Graph, liked_items: List[LikedItem], disliked_items: List[LikedItem]) -> Tuple[str, List[str]]:
    """Converts the graph into a text summary and extracts diverse key tags for filtering."""
    if not graph.nodes:
        return "User has no strong preferences.", []

    # Calculate net strength for each node based on edge weights
    node_strengths = {node: 0 for node in graph.nodes}
    for u, v, data in graph.edges(data=True):
        net_weight = data.get('net_weight', 0)
        node_strengths[u] += net_weight
        node_strengths[v] += net_weight

    # Sort nodes by net strength and select top 5 for diversity across categories
    sorted_nodes = sorted(node_strengths.items(), key=lambda item: item[1], reverse=True)
    top_nodes = sorted_nodes[:5]
    key_tags = [node for node, _ in top_nodes if node_strengths[node] > 0]  # Positive preferences only

    # Ensure diversity by including at least one tag from each category if available
    category_tags = {'occasion': [], 'designStyle': [], 'stoneType': [], 'metalType': []}
    for node, _ in top_nodes:
        if node in sum([item.occasion for item in liked_items + disliked_items], []):
            category_tags['occasion'].append(node)
        elif node in sum([item.designStyle for item in liked_items + disliked_items], []):
            category_tags['designStyle'].append(node)
        elif node in sum([item.stoneType for item in liked_items + disliked_items], []):
            category_tags['stoneType'].append(node)
        elif node in sum([item.metalType for item in liked_items + disliked_items], []):
            category_tags['metalType'].append(node)

    diverse_key_tags = []
    for category in category_tags:
        if category_tags[category]:
            diverse_key_tags.append(category_tags[category][0])  # Take first from each category
    diverse_key_tags.extend(key_tags[:3 - len(diverse_key_tags)])  # Fill with top tags if needed

    # Generate summary with net weights and diverse insights
    summary = f"Key Preferences (diverse tags by category): {diverse_key_tags}\n"
    positive_edges = sorted([edge for edge in graph.edges(data=True) if edge[2].get('net_weight', 0) > 0], 
                           key=lambda x: x[2]['net_weight'], reverse=True)
    summary += "Observed Connections (strongest positive net relationships):\n"
    for u, v, data in positive_edges[:5]:
        summary += f"- Likes '{u}' with '{v}' (Net Strength: {data['net_weight']})\n"

    negative_edges = sorted([edge for edge in graph.edges(data=True) if edge[2].get('net_weight', 0) < 0], 
                           key=lambda x: x[2]['net_weight'])
    if negative_edges:
        summary += "Observed Aversions (strongest negative net relationships):\n"
        for u, v, data in negative_edges[:5]:
            summary += f"- Dislikes '{u}' with '{v}' (Net Strength: {data['net_weight']})\n"

    return summary, diverse_key_tags[:3]  # Limit to 3 for filtering efficiency

def format_candidate_products(products: List[Dict]) -> str:
    """Formats a list of products into a simple string for the LLM prompt, limiting to top 50."""
    formatted_string = "Here is a list of available products (top 50):\n"
    for i, product in enumerate(products[:50], 1):
        tags = product.get('occasion', []) + product.get('designStyle', []) + product.get('stoneType', []) + product.get('metalType', [])
        tags_str = ", ".join(filter(None, tags))
        formatted_string += f"{i}. Product Name: '{product['product_name']}', Tags: [{tags_str}]\n"
    return formatted_string