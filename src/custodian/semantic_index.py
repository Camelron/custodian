"""Semantic search for the Obsidian vault using embeddings."""

import json
import os
from pathlib import Path
from typing import Optional
import numpy as np


class SemanticIndex:
    """Maintains embeddings for semantic search across vault."""
    
    def __init__(self, vault_path: Path, embedder=None):
        """Initialize the semantic index.
        
        Args:
            vault_path: Path to the vault
            embedder: Optional embedder (defaults to sentence-transformers)
        """
        self.vault_path = vault_path
        self.cache_dir = vault_path / ".custodian"
        self.cache_dir.mkdir(exist_ok=True)
        
        self.index_file = self.cache_dir / "index.json"
        self.embeddings_file = self.cache_dir / "embeddings.npy"
        self.metadata_file = self.cache_dir / "file_metadata.json"
        
        # Initialize embedder
        if embedder is None:
            try:
                from sentence_transformers import SentenceTransformer
                self.embedder = SentenceTransformer('all-MiniLM-L6-v2')
                self.embed_fn = lambda texts: self.embedder.encode(texts)
            except ImportError:
                # Fallback: Use simple keyword matching if sentence-transformers not available
                self.embedder = None
                self.embed_fn = None
        else:
            self.embedder = embedder
            self.embed_fn = lambda texts: embedder.encode(texts)
        
        # Load or create index
        self.index = self._load_index()
    
    def _load_index(self) -> dict:
        """Load the index from cache or create new."""
        if self.index_file.exists():
            with open(self.index_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {"documents": [], "metadata": []}
    
    def _save_index(self) -> None:
        """Save the index to cache."""
        with open(self.index_file, 'w', encoding='utf-8') as f:
            json.dump(self.index, f, indent=2)
    
    def _load_embeddings(self) -> Optional[np.ndarray]:
        """Load embeddings from cache."""
        if self.embeddings_file.exists():
            return np.load(self.embeddings_file)
        return None
    
    def _save_embeddings(self, embeddings: np.ndarray) -> None:
        """Save embeddings to cache."""
        np.save(self.embeddings_file, embeddings)
    
    def _get_file_metadata(self) -> dict[str, float]:
        """Get current file modification times for all vault notes.
        
        Returns:
            Dict mapping file paths to modification timestamps
        """
        metadata = {}
        for md_file in self.vault_path.rglob("*.md"):
            # Skip hidden directories
            if any(part.startswith(".") for part in md_file.parts):
                continue
            
            rel_path = str(md_file.relative_to(self.vault_path))
            metadata[rel_path] = md_file.stat().st_mtime
        
        return metadata
    
    def _load_stored_metadata(self) -> dict[str, float]:
        """Load stored file metadata from cache.
        
        Returns:
            Dict mapping file paths to modification timestamps
        """
        if self.metadata_file.exists():
            with open(self.metadata_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def _save_metadata(self, metadata: dict[str, float]) -> None:
        """Save file metadata to cache.
        
        Args:
            metadata: Dict mapping file paths to modification timestamps
        """
        with open(self.metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
    
    def needs_rebuild(self) -> bool:
        """Check if the index needs to be rebuilt.
        
        Returns:
            True if any files have been added, removed, or modified since last index
        """
        # If index doesn't exist, needs rebuild
        if not self.index_file.exists():
            return True
        
        # Get current and stored metadata
        current_metadata = self._get_file_metadata()
        stored_metadata = self._load_stored_metadata()
        
        # Check for new or modified files
        for path, mtime in current_metadata.items():
            if path not in stored_metadata or stored_metadata[path] != mtime:
                return True
        
        # Check for deleted files
        for path in stored_metadata:
            if path not in current_metadata:
                return True
        
        return False
    
    def rebuild_index(self, vault) -> None:
        """Rebuild the entire index from vault contents.
        
        Args:
            vault: ObsidianVault instance
        """
        if self.embed_fn is None:
            print("Warning: Semantic search not available (sentence-transformers not installed)")
            return
        
        print("Rebuilding semantic index...")
        
        documents = []
        metadata = []
        
        # Get all notes
        all_notes = vault.list_notes()
        
        for note_path in all_notes:
            try:
                content = vault.read_note(note_path)
                
                # Store document and metadata
                documents.append(content)
                metadata.append({
                    "path": note_path,
                    "title": Path(note_path).stem,
                })
            except Exception as e:
                print(f"Warning: Could not index {note_path}: {e}")
        
        # Generate embeddings
        if documents:
            embeddings = self.embed_fn(documents)
            
            # Save to cache
            self.index = {"documents": documents, "metadata": metadata}
            self._save_index()
            self._save_embeddings(embeddings)
            
            # Save file metadata for change tracking
            file_metadata = self._get_file_metadata()
            self._save_metadata(file_metadata)
            
            print(f"Indexed {len(documents)} documents")
        else:
            print("No documents to index")
    
    def search(self, query: str, top_k: int = 3) -> list[dict]:
        """Search for relevant documents.
        
        Args:
            query: Search query
            top_k: Number of results to return
            
        Returns:
            List of dicts with 'path', 'title', 'content', 'score'
        """
        if self.embed_fn is None:
            # Fallback: Simple keyword search
            return self._keyword_search(query, top_k)
        
        # Load embeddings
        embeddings = self._load_embeddings()
        
        if embeddings is None or len(self.index["documents"]) == 0:
            return []
        
        # Encode query
        query_embedding = self.embed_fn([query])[0]
        
        # Compute cosine similarity
        similarities = np.dot(embeddings, query_embedding) / (
            np.linalg.norm(embeddings, axis=1) * np.linalg.norm(query_embedding)
        )
        
        # Get top-k results
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        
        results = []
        for idx in top_indices:
            if similarities[idx] > 0.3:  # Threshold for relevance
                results.append({
                    "path": self.index["metadata"][idx]["path"],
                    "title": self.index["metadata"][idx]["title"],
                    "content": self.index["documents"][idx],
                    "score": float(similarities[idx]),
                })
        
        return results
    
    def _keyword_search(self, query: str, top_k: int = 3) -> list[dict]:
        """Fallback keyword-based search."""
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        results = []
        for i, doc in enumerate(self.index["documents"]):
            doc_lower = doc.lower()
            
            # Count matching words
            doc_words = set(doc_lower.split())
            matches = len(query_words & doc_words)
            
            if matches > 0:
                results.append({
                    "path": self.index["metadata"][i]["path"],
                    "title": self.index["metadata"][i]["title"],
                    "content": doc,
                    "score": matches / len(query_words),
                })
        
        # Sort by score and return top-k
        results.sort(key=lambda x: x["score"], reverse=True)
        return results[:top_k]
    
    def update_document(self, path: str, content: str) -> None:
        """Update or add a document to the index.
        
        Args:
            path: Relative path to the note
            content: Note content
        """
        if self.embed_fn is None:
            return
        
        # Check if document exists
        for i, meta in enumerate(self.index["metadata"]):
            if meta["path"] == path:
                # Update existing
                self.index["documents"][i] = content
                
                # Recompute embeddings for this document
                embeddings = self._load_embeddings()
                if embeddings is not None:
                    new_embedding = self.embed_fn([content])[0]
                    embeddings[i] = new_embedding
                    self._save_embeddings(embeddings)
                
                self._save_index()
                return
        
        # Add new document
        self.index["documents"].append(content)
        self.index["metadata"].append({
            "path": path,
            "title": Path(path).stem,
        })
        
        # Recompute all embeddings (for simplicity)
        embeddings = self.embed_fn(self.index["documents"])
        self._save_embeddings(embeddings)
        self._save_index()

