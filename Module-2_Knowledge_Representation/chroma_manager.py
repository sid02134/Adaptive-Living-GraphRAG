"""
Module 2: Knowledge Representation
File: chroma_manager.py
Purpose: Manage ChromaDB collection persistent storage and vector search queries.
"""

import os
import uuid
from pathlib import Path
from typing import List, Dict, Any, Optional

try:
    from .config import Module2Config
    from .exceptions import ChromaDBError
    from .utils import logger
except (ImportError, ValueError):
    try:
        import importlib
        _mod = importlib.import_module("Module-2_Knowledge_Representation.config")
        Module2Config = _mod.Module2Config
    except (ImportError, AttributeError):
        import importlib.util
        if "Module-2_Knowledge_Representation.config" in sys.modules:
            Module2Config = sys.modules["Module-2_Knowledge_Representation.config"].Module2Config
        else:
            _cfg_path = Path(__file__).resolve().parent / "config.py"
            _spec = importlib.util.spec_from_file_location("Module-2_Knowledge_Representation.config", _cfg_path)
            _mod = importlib.util.module_from_spec(_spec)
            sys.modules["Module-2_Knowledge_Representation.config"] = _mod
            _spec.loader.exec_module(_mod)
            Module2Config = _mod.Module2Config
    try:
        from exceptions import ChromaDBError
    except (ImportError, AttributeError):
        import importlib.util
        _ex_path = Path(__file__).resolve().parent / "exceptions.py"
        _spec = importlib.util.spec_from_file_location("module2_exceptions", _ex_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        ChromaDBError = getattr(_mod, "ChromaDBError")
    try:
        from utils import logger
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("module2_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        logger = getattr(_mod, "logger")



class ChromaManager:
    """Manages persistent document storage and similarity search in ChromaDB.

    Attributes:
        db_path (str): Persistent directory path for ChromaDB.
        collection_name (str): ChromaDB collection name.
        client (Any): ChromaDB client instance.
        collection (Any): Active ChromaDB collection handle.
    """

    def __init__(
        self,
        db_path: str = Module2Config.CHROMADB_PATH,
        collection_name: str = Module2Config.COLLECTION_NAME
    ) -> None:
        """Initialize ChromaManager with database path and collection name.

        Args:
            db_path (str): Directory path to persist ChromaDB storage.
            collection_name (str): Name of collection to store vector chunks.
        """
        self.db_path = db_path
        self.collection_name = collection_name
        self.client = None
        self.collection = None
        self._init_db()

    def _init_db(self) -> None:
        """Initialize ChromaDB client and get or create target collection."""
        try:
            os.makedirs(self.db_path, exist_ok=True)
            import chromadb

            logger.info(f"Initializing ChromaDB persistent client at: {self.db_path}")
            self.client = chromadb.PersistentClient(path=self.db_path)
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                metadata={"hnsw:space": "cosine"}
            )
            logger.info(f"ChromaDB collection '{self.collection_name}' ready. Count: {self.collection.count()}")
        except Exception as e:
            logger.warning(f"Could not initialize native ChromaDB client ({e}). Initializing in-memory fallback vector store.")
            self._init_fallback_store()

    def _init_fallback_store(self) -> None:
        """Initialize lightweight fallback vector storage dictionary for offline operations."""
        self.fallback_data = []  # List of dicts with id, document, embedding, metadata

    def add_chunks(
        self,
        chunks: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """Add text chunks, embeddings, and metadatas to ChromaDB collection.

        Args:
            chunks (List[str]): List of text chunk strings.
            embeddings (List[List[float]]): Corresponding dense vector embeddings.
            metadatas (List[Dict[str, Any]]): Metadata dictionaries for each chunk.
            ids (Optional[List[str]]): Optional list of unique chunk IDs.

        Returns:
            List[str]: List of generated/provided chunk IDs.

        Raises:
            ChromaDBError: If insertion fails.
        """
        if not chunks:
            return []

        if ids is None:
            ids = [f"chunk_{uuid.uuid4().hex[:8]}" for _ in range(len(chunks))]

        try:
            if self.collection is not None:
                if hasattr(self.collection, "upsert"):
                    self.collection.upsert(
                        documents=chunks,
                        embeddings=embeddings,
                        metadatas=metadatas,
                        ids=ids
                    )
                else:
                    self.collection.add(
                        documents=chunks,
                        embeddings=embeddings,
                        metadatas=metadatas,
                        ids=ids
                    )
                logger.info(
                    f"Successfully stored {len(chunks)} chunks in ChromaDB collection '{self.collection_name}' "
                    f"(collection total: {self.collection.count()})."
                )
            else:
                existing_by_id = {item["id"]: idx for idx, item in enumerate(self.fallback_data)}
                for chunk, emb, meta, cid in zip(chunks, embeddings, metadatas, ids):
                    record = {
                        "id": cid,
                        "document": chunk,
                        "embedding": emb,
                        "metadata": meta
                    }
                    if cid in existing_by_id:
                        self.fallback_data[existing_by_id[cid]] = record
                    else:
                        existing_by_id[cid] = len(self.fallback_data)
                        self.fallback_data.append(record)
                logger.info(f"Stored {len(chunks)} chunks in fallback vector store.")
            return ids
        except Exception as e:
            logger.error(f"Failed to add chunks to ChromaDB: {e}")
            raise ChromaDBError(f"ChromaDB insertion error: {e}") from e

    def delete_by_source(self, source_file: str) -> int:
        """Delete existing chunks belonging to a given filename before re-indexing."""
        if not source_file:
            return 0
        try:
            if self.collection is not None:
                existing = self.collection.get(where={"source_file": source_file}, include=[])
                ids = existing.get("ids", []) if existing else []
                if ids:
                    self.collection.delete(ids=ids)
                    logger.info(f"Removed {len(ids)} previous chunks for '{source_file}' from '{self.collection_name}'.")
                return len(ids)
            elif hasattr(self, "fallback_data"):
                before = len(self.fallback_data)
                self.fallback_data = [
                    item for item in self.fallback_data
                    if item.get("metadata", {}).get("source_file") != source_file
                ]
                return before - len(self.fallback_data)
        except Exception as e:
            logger.warning(f"Could not clean previous chunks for '{source_file}': {e}")
        return 0

    def _matches_where(self, metadata: Dict[str, Any], where: Optional[Dict[str, Any]]) -> bool:
        """Evaluate a Chroma-style metadata filter against an in-memory metadata dict."""
        if not where:
            return True
        for key, val in where.items():
            if key == "$and" and isinstance(val, list):
                if not all(self._matches_where(metadata, sub) for sub in val):
                    return False
            elif key == "$or" and isinstance(val, list):
                if not any(self._matches_where(metadata, sub) for sub in val):
                    return False
            elif isinstance(val, dict) and "$in" in val and isinstance(val["$in"], list):
                if metadata.get(key) not in val["$in"]:
                    return False
            elif metadata.get(key) != val:
                return False
        return True

    def query_similarity(
        self,
        query_embedding: List[float],
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Query ChromaDB for vector similarity matching, optionally filtered by metadata.

        Args:
            query_embedding (List[float]): Query vector embedding.
            n_results (int): Number of top results to retrieve.
            where (Optional[Dict[str, Any]]): Optional ChromaDB metadata filter (e.g. {"source_file": "..."}).

        Returns:
            List[Dict[str, Any]]: List of matching records containing id, document, distance, similarity, metadata.
        """
        try:
            if self.collection is not None:
                available_count = self.collection.count()
                if where:
                    matched = self.collection.get(where=where, include=[])
                    available_count = len(matched.get("ids", [])) if matched else 0

                if available_count == 0:
                    return []

                effective_n = max(1, min(int(n_results), available_count))
                query_kwargs: Dict[str, Any] = {
                    "query_embeddings": [query_embedding],
                    "n_results": effective_n,
                    "include": ["documents", "metadatas", "distances"],
                }
                if where:
                    query_kwargs["where"] = where

                results = self.collection.query(**query_kwargs)

                formatted = []
                if results and "ids" in results and results["ids"]:
                    ids = results["ids"][0]
                    docs = results["documents"][0]
                    metas = results["metadatas"][0]
                    dists = results["distances"][0]

                    for cid, doc, meta, dist in zip(ids, docs, metas, dists):
                        # Cosine distance to similarity: similarity = 1 - distance
                        similarity = max(0.0, min(1.0, 1.0 - float(dist)))
                        formatted.append({
                            "id": cid,
                            "document": doc,
                            "metadata": meta,
                            "distance": float(dist),
                            "similarity_score": similarity
                        })
                return formatted
            else:
                return self._fallback_query(query_embedding, n_results, where=where)
        except Exception as e:
            logger.error(f"ChromaDB query failed: {e}")
            raise ChromaDBError(f"ChromaDB query error: {e}") from e

    def get_document_chunks(
        self,
        where: Dict[str, Any],
        limit: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Fetch ordered chunks belonging to a specific document filter."""
        if not where:
            return []
        try:
            items: List[Dict[str, Any]] = []
            if self.collection is not None:
                res = self.collection.get(where=where, include=["documents", "metadatas"])
                ids = res.get("ids", []) if res else []
                docs = res.get("documents", []) if res else []
                metas = res.get("metadatas", []) if res else []
                for cid, doc, meta in zip(ids, docs, metas):
                    items.append({
                        "id": cid,
                        "document": doc,
                        "metadata": meta or {},
                        "distance": 0.0,
                        "similarity_score": 0.5,
                    })
            elif hasattr(self, "fallback_data"):
                for row in self.fallback_data:
                    meta = row.get("metadata", {}) or {}
                    if self._matches_where(meta, where):
                        items.append({
                            "id": row["id"],
                            "document": row["document"],
                            "metadata": meta,
                            "distance": 0.0,
                            "similarity_score": 0.5,
                        })

            items.sort(key=lambda x: int((x.get("metadata") or {}).get("chunk_index", 0)))
            if limit is not None:
                return items[:limit]
            return items
        except Exception as e:
            logger.warning(f"Failed to fetch filtered document chunks ({where}): {e}")
            return []

    def get_corpus_chunks(
        self,
        where: Optional[Dict[str, Any]] = None,
        limit: int = 800
    ) -> List[Dict[str, Any]]:
        """Fetch chunks across selected documents (or entire corpus) for lexical BM25 scoring."""
        try:
            items: List[Dict[str, Any]] = []
            if self.collection is not None:
                get_kwargs: Dict[str, Any] = {"include": ["documents", "metadatas"], "limit": limit}
                if where:
                    get_kwargs["where"] = where
                res = self.collection.get(**get_kwargs)
                ids = res.get("ids", []) if res else []
                docs = res.get("documents", []) if res else []
                metas = res.get("metadatas", []) if res else []
                for cid, doc, meta in zip(ids, docs, metas):
                    items.append({
                        "id": cid,
                        "document": doc,
                        "metadata": meta or {},
                        "distance": 0.5,
                        "similarity_score": 0.0,
                    })
            elif hasattr(self, "fallback_data"):
                for row in self.fallback_data:
                    meta = row.get("metadata", {}) or {}
                    if self._matches_where(meta, where):
                        items.append({
                            "id": row["id"],
                            "document": row["document"],
                            "metadata": meta,
                            "distance": 0.5,
                            "similarity_score": 0.0,
                        })
                        if len(items) >= limit:
                            break
            return items
        except Exception as e:
            logger.warning(f"Failed to fetch corpus chunks ({where}): {e}")
            return []

    def list_documents(self) -> List[Dict[str, Any]]:
        """List indexed PDF documents stored in the ChromaDB collection."""
        docs_map: Dict[str, Dict[str, Any]] = {}
        try:
            if self.collection is not None:
                res = self.collection.get(include=["metadatas"])
                metas = res.get("metadatas", []) if res else []
            else:
                metas = [item.get("metadata", {}) for item in getattr(self, "fallback_data", [])]

            for meta in metas:
                if not meta:
                    continue
                fname = meta.get("filename") or meta.get("source_file") or ""
                if not fname.lower().endswith(".pdf"):
                    continue
                doc_id = meta.get("document_id") or fname
                if fname not in docs_map:
                    docs_map[fname] = {
                        "document_id": doc_id,
                        "filename": fname,
                        "chunk_count": 0,
                    }
                if meta.get("document_id") and docs_map[fname]["document_id"] == fname:
                    docs_map[fname]["document_id"] = meta["document_id"]
                docs_map[fname]["chunk_count"] += 1

            return sorted(docs_map.values(), key=lambda d: d["filename"].lower())
        except Exception as e:
            logger.warning(f"Could not list indexed documents from ChromaDB: {e}")
            return []

    def _fallback_query(
        self,
        query_embedding: List[float],
        n_results: int,
        where: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Perform fallback cosine similarity calculation across fallback store."""
        import numpy as np
        if not hasattr(self, "fallback_data") or not self.fallback_data:
            return []

        q_vec = np.array(query_embedding)
        q_norm = np.linalg.norm(q_vec)

        scored = []
        for item in self.fallback_data:
            meta = item.get("metadata", {}) or {}
            if not self._matches_where(meta, where):
                continue
            c_vec = np.array(item["embedding"])
            c_norm = np.linalg.norm(c_vec)
            if q_norm > 0 and c_norm > 0:
                sim = float(np.dot(q_vec, c_vec) / (q_norm * c_norm))
            else:
                sim = 0.0
            dist = 1.0 - sim
            scored.append({
                "id": item["id"],
                "document": item["document"],
                "metadata": meta,
                "distance": dist,
                "similarity_score": sim
            })

        scored.sort(key=lambda x: x["similarity_score"], reverse=True)
        return scored[:n_results]

    def get_stats(self) -> Dict[str, Any]:
        """Get collection statistics.

        Returns:
            Dict[str, Any]: Count and collection details.
        """
        if self.collection is not None:
            return {
                "collection_name": self.collection_name,
                "total_chunks": self.collection.count(),
                "db_path": self.db_path
            }
        return {
            "collection_name": self.collection_name,
            "total_chunks": len(getattr(self, "fallback_data", [])),
            "db_path": "in_memory_fallback"
        }


if __name__ == "__main__":
    manager = ChromaManager()
    stats = manager.get_stats()
    print("ChromaManager initialized:", stats)
