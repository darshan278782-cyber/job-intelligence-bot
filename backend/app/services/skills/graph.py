"""
Skill relationship graph.

Uses NetworkX to build a directed graph of skill relationships
and perform graph-based traversal for deep skill inference.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Any, Set
import networkx as nx

from app.utils.logger import structlog

logger = structlog.get_logger(__name__)


class SkillGraph:
    """Directed graph representing skill dependencies and inferences."""

    def __init__(self, taxonomy_path: str | Path | None = None):
        self.graph = nx.DiGraph()
        self.taxonomy: Dict[str, Any] = {}
        
        if taxonomy_path is None:
            # Default to the taxonomy.json in the same directory
            taxonomy_path = Path(__file__).parent / "taxonomy.json"
            
        self.taxonomy_path = Path(taxonomy_path)
        self.load_taxonomy()
        self.build_graph()

    def load_taxonomy(self) -> None:
        """Load skill taxonomy from JSON file."""
        try:
            if self.taxonomy_path.exists():
                with open(self.taxonomy_path, "r", encoding="utf-8") as f:
                    self.taxonomy = json.load(f)
                logger.info("Successfully loaded skill taxonomy", path=str(self.taxonomy_path), count=len(self.taxonomy))
            else:
                logger.warning("Taxonomy file not found, initializing empty", path=str(self.taxonomy_path))
                self.taxonomy = {}
        except Exception as e:
            logger.error("Failed to load skill taxonomy", path=str(self.taxonomy_path), error=str(e))
            self.taxonomy = {}

    def build_graph(self) -> None:
        """Build the directed graph from the taxonomy."""
        self.graph.clear()
        
        # 1. Add all skills as nodes with their categories and display names
        for skill_key, info in self.taxonomy.items():
            self.graph.add_node(
                skill_key,
                name=info.get("name", skill_key),
                category=info.get("category", "unknown")
            )
            
            # Index aliases as well so we can resolve them to the main node
            aliases = info.get("aliases", [])
            for alias in aliases:
                normalized_alias = alias.lower().strip()
                if normalized_alias != skill_key:
                    # Add alias node pointing to the canonical node
                    self.graph.add_node(normalized_alias, name=alias, is_alias=True, canonical=skill_key)
                    self.graph.add_edge(normalized_alias, skill_key, weight=1.0, type="alias")

        # 2. Add inference edges
        for skill_key, info in self.taxonomy.items():
            inferred_skills = info.get("inferred", [])
            for inferred in inferred_skills:
                normalized_inferred = inferred.lower().strip()
                
                # Ensure the inferred node exists in the graph
                if not self.graph.has_node(normalized_inferred):
                    self.graph.add_node(normalized_inferred, name=inferred, category="unknown")
                
                # Add directed edge: skill_key -> normalized_inferred
                # Weight represents strength of connection (closer to 1.0 is stronger)
                self.graph.add_edge(
                    skill_key,
                    normalized_inferred,
                    weight=0.85,
                    type="inference"
                )

    def resolve_skill(self, skill_name: str) -> str:
        """Resolve a skill name or alias to its canonical lowercase form."""
        name_lower = skill_name.lower().strip()
        
        # Check if it's already a node
        if self.graph.has_node(name_lower):
            node_data = self.graph.nodes[name_lower]
            if node_data.get("is_alias", False):
                return node_data["canonical"]
            return name_lower
            
        # Do a fallback check: check if any skill's name matches exactly
        for node, data in self.graph.nodes(data=True):
            if data.get("name", "").lower() == name_lower:
                if data.get("is_alias", False):
                    return data["canonical"]
                return node
                
        return name_lower

    def get_inferred_skills(self, explicit_skills: List[str], max_depth: int = 2) -> Dict[str, Dict[str, Any]]:
        """
        Traverse the graph from explicit skills to find all inferred skills.
        
        Returns a dictionary mapping:
            inferred_skill_canonical_name -> {
                "name": Display Name,
                "category": Category,
                "confidence_score": calculated based on distance,
                "path": path from explicit skill
            }
        """
        inferred_map: Dict[str, Dict[str, Any]] = {}
        explicit_canonical: Set[str] = set()
        
        # Resolve all explicit skills to canonical names
        for skill in explicit_skills:
            canonical = self.resolve_skill(skill)
            explicit_canonical.add(canonical)
            
        for root_skill in explicit_canonical:
            if not self.graph.has_node(root_skill):
                continue
                
            # Perform Breadth-First Search (BFS) to find descendants up to max_depth
            # NetworkX does not have a depth-limited BFS descendants built-in, so we write a simple one
            visited = {root_skill: 0}
            queue = [root_skill]
            
            while queue:
                current = queue.pop(0)
                current_depth = visited[current]
                
                if current_depth >= max_depth:
                    continue
                    
                # Traverse outgoing edges
                for neighbor in self.graph.successors(current):
                    edge_data = self.graph.edges[current, neighbor]
                    
                    # Ignore alias edges since they just map to canonical names
                    if edge_data.get("type") == "alias":
                        continue
                        
                    depth_to_neighbor = current_depth + 1
                    
                    if neighbor not in visited or depth_to_neighbor < visited[neighbor]:
                        visited[neighbor] = depth_to_neighbor
                        queue.append(neighbor)

            # Calculate confidence score based on distance (distance decay)
            for skill_node, depth in visited.items():
                # Skip the root skill itself and any other explicitly declared skill
                if skill_node in explicit_canonical:
                    continue
                    
                # Distance decay formula: confidence = base_weight ^ depth
                # depth 1 = 0.85, depth 2 = 0.72
                base_confidence = 0.85
                confidence = round(base_confidence ** depth, 2)
                
                node_data = self.graph.nodes[skill_node]
                display_name = node_data.get("name", skill_node.title())
                category = node_data.get("category", "unknown")
                
                # If already inferred via another path, keep the highest confidence
                if skill_node in inferred_map:
                    if confidence > inferred_map[skill_node]["confidence_score"]:
                        inferred_map[skill_node]["confidence_score"] = confidence
                        inferred_map[skill_node]["depth"] = depth
                else:
                    inferred_map[skill_node] = {
                        "name": display_name,
                        "category": category,
                        "confidence_score": confidence,
                        "depth": depth,
                        "source": "graph_inference"
                    }
                    
        return inferred_map

    def export_visualization_data(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Export nodes and edges in a format suitable for D3.js or other frontend graph libraries.
        Excludes aliases to keep the visualization clean.
        """
        nodes = []
        edges = []
        
        # Export non-alias nodes
        for node, data in self.graph.nodes(data=True):
            if data.get("is_alias", False):
                continue
            nodes.append({
                "id": node,
                "name": data.get("name", node.title()),
                "category": data.get("category", "unknown")
            })
            
        # Export non-alias edges
        for u, v, data in self.graph.edges(data=True):
            if data.get("type") == "alias":
                continue
            edges.append({
                "source": u,
                "target": v,
                "weight": data.get("weight", 1.0),
                "type": data.get("type", "inference")
            })
            
        return {"nodes": nodes, "links": edges}


# Singleton instance
_skill_graph = None

def get_skill_graph(taxonomy_path: str | Path | None = None) -> SkillGraph:
    """Get or create the global SkillGraph singleton."""
    global _skill_graph
    if _skill_graph is None:
        _skill_graph = SkillGraph(taxonomy_path)
    return _skill_graph
