"""
Module 2: Knowledge Representation
File: neo4j_manager.py
Purpose: Neo4j graph database manager supporting node/edge batching, indexes, and queries.
"""

import re
import sys
import time
import threading
from typing import List, Dict, Any, Optional
from pathlib import Path
try:
    from .config import Module2Config
    from .exceptions import Neo4jConnectionError
    from .utils import logger, chunk_iterable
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
        from exceptions import Neo4jConnectionError
    except (ImportError, AttributeError):
        import importlib.util
        _ex_path = Path(__file__).resolve().parent / "exceptions.py"
        _spec = importlib.util.spec_from_file_location("module2_exceptions", _ex_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        Neo4jConnectionError = getattr(_mod, "Neo4jConnectionError")
    try:
        from utils import logger, chunk_iterable
    except (ImportError, AttributeError):
        import importlib.util
        _ut_path = Path(__file__).resolve().parent / "utils.py"
        _spec = importlib.util.spec_from_file_location("module2_utils", _ut_path)
        _mod = importlib.util.module_from_spec(_spec)
        _spec.loader.exec_module(_mod)
        logger = getattr(_mod, "logger")
        chunk_iterable = getattr(_mod, "chunk_iterable")



class Neo4jManager:
    """Manages connection, constraints, batch write transactions, and Cypher queries in Neo4j.

    Attributes:
        uri (str): Neo4j bolt URI.
        username (str): Database username.
        password (str): Database password.
        driver (Any): Neo4j Driver object.
    """

    def __init__(
        self,
        uri: str = Module2Config.NEO4J_URI,
        username: str = Module2Config.NEO4J_USERNAME,
        password: str = Module2Config.NEO4J_PASSWORD,
        database: str = Module2Config.NEO4J_DATABASE,
        connection_timeout: float = Module2Config.NEO4J_CONNECTION_TIMEOUT,
        max_retries: int = Module2Config.NEO4J_MAX_RETRIES,
        retry_delay: float = Module2Config.NEO4J_RETRY_DELAY,
    ) -> None:
        """Initialize Neo4jManager with connection credentials.

        Args:
            uri (str): Neo4j connection bolt URL.
            username (str): Username.
            password (str): Password.
            database (str): Neo4j database name.
        """
        self.uri = uri
        self.username = username
        self.password = password
        self.database = database
        self.connection_timeout = connection_timeout
        self.max_retries = max(1, int(max_retries))
        self.retry_delay = max(0.0, float(retry_delay))
        self.driver = None
        self._fallback_mode = False
        self._conn_lock = threading.Lock()
        self._last_reconnect_attempt = 0.0
        self._last_verified_at = 0.0
        self._reconnect_cooldown = 1.5
        self._init_fallback_graph()
        self._init_connection()

    def verify_connectivity(self) -> None:
        """Verify connectivity through the initialized Neo4j driver."""
        if self.driver is None or self._fallback_mode:
            raise Neo4jConnectionError("Neo4j driver is unavailable.")
        self.driver.verify_connectivity()
        self._last_verified_at = time.monotonic()

    def ensure_connected(self, force: bool = False) -> bool:
        """Ensure an active Neo4j driver connection, reconnecting cleanly when Neo4j recovers."""
        with self._conn_lock:
            now = time.monotonic()
            if self.driver is not None and not self._fallback_mode:
                if not force and (now - self._last_verified_at) < 5.0:
                    return True
                try:
                    self.driver.verify_connectivity()
                    self._last_verified_at = time.monotonic()
                    return True
                except Exception as exc:
                    logger.warning(
                        "Lost connection to Neo4j (error type: %s). Attempting reconnect...",
                        type(exc).__name__,
                    )
                    self._close_driver_silently()
                    self._fallback_mode = True
            elif not force and (now - self._last_reconnect_attempt) < self._reconnect_cooldown:
                return False

            self._last_reconnect_attempt = time.monotonic()
            return self._init_connection(retries=1 if not force else self.max_retries)

    def _close_driver_silently(self) -> None:
        """Safely close any existing Neo4j driver without raising."""
        if self.driver is not None:
            try:
                self.driver.close()
            except Exception:
                pass
            self.driver = None

    def _init_connection(self, retries: Optional[int] = None) -> bool:
        """Connect to Neo4j database with bounded retries and create initial indexes."""
        attempts = max(1, retries if retries is not None else self.max_retries)
        last_error: Optional[Exception] = None

        try:
            from neo4j import GraphDatabase
        except Exception as exc:
            logger.warning("Neo4j Python driver unavailable (error type: %s).", type(exc).__name__)
            self._close_driver_silently()
            self._fallback_mode = True
            return False

        for attempt in range(1, attempts + 1):
            self._close_driver_silently()
            try:
                logger.info(
                    "Connecting to Neo4j database at %s (database='%s', attempt %s/%s).",
                    self.uri,
                    self.database,
                    attempt,
                    attempts,
                )
                self.driver = GraphDatabase.driver(
                    self.uri,
                    auth=(self.username, self.password),
                    connection_timeout=self.connection_timeout,
                    max_connection_lifetime=3600,
                )
                self._fallback_mode = False
                self.verify_connectivity()
                logger.info("Successfully connected to Neo4j (database='%s').", self.database)
                self._create_indexes()
                return True
            except Exception as exc:
                last_error = exc
                self._close_driver_silently()
                self._fallback_mode = True
                if attempt < attempts and self.retry_delay > 0:
                    time.sleep(self.retry_delay)

        logger.warning(
            "Could not connect to Neo4j database (error type: %s). "
            "Operating in temporary in-memory graph fallback mode.",
            type(last_error).__name__ if last_error else "UnknownError",
        )
        return False

    def _init_fallback_graph(self) -> None:
        """Initialize in-memory fallback graph store if not already populated."""
        if not hasattr(self, "nodes") or not isinstance(self.nodes, dict):
            self.nodes = {}  # (type, id) -> properties
        if not hasattr(self, "edges") or not isinstance(self.edges, list):
            self.edges = []  # dict of edge properties

    def _create_indexes(self) -> None:
        """Create Cypher database indexes for fast query execution."""
        index_queries = [
            "CREATE CONSTRAINT IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (c:Chunk) REQUIRE c.id IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (e:Entity) REQUIRE e.name IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (t:Topic) REQUIRE t.name IS UNIQUE",
            "CREATE CONSTRAINT IF NOT EXISTS FOR (k:Keyword) REQUIRE k.name IS UNIQUE",
            "CREATE INDEX IF NOT EXISTS FOR (e:Entity) ON (e.label)"
        ]
        try:
            with self.driver.session(database=self.database) as session:
                for q in index_queries:
                    session.run(q)
            logger.info("Neo4j constraints and indexes verified.")
        except Exception as e:
            logger.warning("Failed to create Neo4j indexes (error type: %s).", type(e).__name__)

    def batch_insert_graph_data(self, relationships_dict: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        """Insert nodes and relationships into Neo4j in batch transactions.

        Returns an explicit storage status dict distinguishing persistent Neo4j
        writes from in-memory fallback writes.
        """
        self.ensure_connected()
        if self._fallback_mode or self.driver is None:
            self._fallback_batch_insert(relationships_dict)
            return {
                "persistent": False,
                "storage_mode": "memory_fallback",
                "database": "in_memory",
            }

        try:
            with self.driver.session(database=self.database) as session:
                # 1. Batch Insert CONTAINS (Document -> Chunk)
                contains_list = relationships_dict.get("CONTAINS", [])
                if contains_list:
                    cypher = """
                    UNWIND $batch AS row
                    MERGE (d:Document {id: row.source_id})
                    MERGE (c:Chunk {id: row.target_id})
                    ON CREATE SET c.source_document = row.source_document, c.page_number = row.page_number
                    MERGE (d)-[:CONTAINS]->(c)
                    """
                    session.run(cypher, batch=contains_list)

                # 2. Batch Insert MENTIONS (Chunk -> Entity)
                mentions_list = relationships_dict.get("MENTIONS", [])
                if mentions_list:
                    cypher = """
                    UNWIND $batch AS row
                    MERGE (c:Chunk {id: row.source_id})
                    MERGE (e:Entity {name: row.target_id})
                    ON CREATE SET e.label = row.entity_label,
                                  e.source_document = row.source_document,
                                  e.page_number = row.page_number
                    ON MATCH SET e.label = coalesce(e.label, row.entity_label),
                                 e.source_document = coalesce(e.source_document, row.source_document)
                    MERGE (c)-[:MENTIONS]->(e)
                    """
                    session.run(cypher, batch=mentions_list)

                # 3. Batch Insert Typed Predicate-Backed Semantic Links (Entity -[PREDICATE]-> Entity)
                related_list = relationships_dict.get("RELATED_TO", [])
                if related_list:
                    by_rel_type: Dict[str, List[Dict[str, Any]]] = {}
                    for row in related_list:
                        raw_rel = str(row.get("rel_type") or "RELATED_TO").upper()
                        safe_rel = re.sub(r"[^A-Z0-9_]", "_", raw_rel).strip("_") or "RELATED_TO"
                        if not safe_rel[0].isalpha():
                            safe_rel = f"REL_{safe_rel}"
                        by_rel_type.setdefault(safe_rel, []).append(row)

                    for safe_rel, rel_rows in by_rel_type.items():
                        cypher = f"""
                        UNWIND $batch AS row
                        MERGE (e1:Entity {{name: row.source_id}})
                        ON CREATE SET e1.label = coalesce(row.source_label, 'CONCEPT'),
                                      e1.source_document = row.source_document,
                                      e1.page_number = row.page_number
                        MERGE (e2:Entity {{name: row.target_id}})
                        ON CREATE SET e2.label = coalesce(row.target_label, 'CONCEPT'),
                                      e2.source_document = row.source_document,
                                      e2.page_number = row.page_number
                        MERGE (e1)-[r:{safe_rel}]->(e2)
                        ON CREATE SET r.weight = coalesce(row.weight, 1.0),
                                      r.context_chunk = row.context_chunk,
                                      r.source_document = row.source_document,
                                      r.page_number = row.page_number,
                                      r.evidence = row.evidence
                        ON MATCH SET r.weight = coalesce(r.weight, 1.0) + 1.0,
                                     r.evidence = coalesce(r.evidence, row.evidence),
                                     r.source_document = coalesce(r.source_document, row.source_document)
                        """
                        session.run(cypher, batch=rel_rows)

                # 4. Batch Insert BELONGS_TO (Chunk -> Topic)
                belongs_list = relationships_dict.get("BELONGS_TO", [])
                if belongs_list:
                    cypher = """
                    UNWIND $batch AS row
                    MERGE (c:Chunk {id: row.source_id})
                    MERGE (t:Topic {name: row.target_id})
                    MERGE (c)-[:BELONGS_TO]->(t)
                    """
                    session.run(cypher, batch=belongs_list)

                # 5. Batch Insert HAS_KEYWORD (Chunk -> Keyword)
                keyword_list = relationships_dict.get("HAS_KEYWORD", [])
                if keyword_list:
                    cypher = """
                    UNWIND $batch AS row
                    MERGE (c:Chunk {id: row.source_id})
                    MERGE (k:Keyword {name: row.target_id})
                    MERGE (c)-[:HAS_KEYWORD]->(k)
                    """
                    session.run(cypher, batch=keyword_list)

            logger.info("Successfully completed Neo4j batch insertion (persistent database='%s').", self.database)
            return {
                "persistent": True,
                "storage_mode": "neo4j",
                "database": self.database,
            }
        except Exception as e:
            logger.error("Neo4j batch insertion error (error type: %s).", type(e).__name__)
            raise Neo4jConnectionError(
                f"Neo4j batch execution failed (error type: {type(e).__name__})."
            ) from e

    def get_document_entity_counts(
        self, documents: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Optional[int]]]:
        """Return distinct entities connected to each document's chunks in one query."""
        self.ensure_connected()
        if self._fallback_mode or self.driver is None:
            return None

        document_rows = [
            {
                "document_id": str(document.get("document_id") or document.get("filename") or ""),
                "filename": str(document.get("filename") or ""),
                "chunk_count": document.get("chunk_count"),
            }
            for document in documents
            if document.get("document_id") or document.get("filename")
        ]
        if not document_rows:
            return {}

        query = """
        UNWIND $documents AS document
        OPTIONAL MATCH (chunk:Chunk)
        WHERE chunk.id STARTS WITH document.document_id + '_chunk_'
           OR chunk.source_document = document.filename
        OPTIONAL MATCH (chunk)-[:MENTIONS]->(entity:Entity)
        RETURN document.document_id AS document_id,
               count(DISTINCT chunk) AS graph_chunk_count,
               count(DISTINCT entity) AS entity_count
        """
        with self.driver.session(database=self.database) as session:
            result = session.run(query, documents=document_rows)
            expected_chunk_counts = {
                document["document_id"]: document["chunk_count"]
                for document in document_rows
            }
            counts = {}
            for row in result:
                document_id = row["document_id"]
                expected_chunk_count = expected_chunk_counts.get(document_id)
                graph_chunk_count = int(row["graph_chunk_count"])
                counts[document_id] = (
                    int(row["entity_count"])
                    if expected_chunk_count is None or graph_chunk_count == expected_chunk_count
                    else None
                )

        return {
            row["document_id"]: counts.get(row["document_id"])
            for row in document_rows
        }

    def query_subgraph(self, entity_names: List[str], max_depth: int = 2) -> Dict[str, Any]:
        """Retrieve entity subgraphs with semantic labels and evidence properties."""
        self.ensure_connected()
        if self._fallback_mode or self.driver is None:
            return self._fallback_query_subgraph(entity_names)

        lower_names = [n.lower() for n in entity_names if n]
        query = """
        MATCH (e:Entity)
        WHERE toLower(e.name) IN $lower_names
        OPTIONAL MATCH (e)-[r]-(target)
        WHERE target IS NULL OR target:Entity OR target:Chunk OR target:Document
        RETURN e.name AS source,
               coalesce(e.label, labels(e)[0]) AS source_label,
               e.source_document AS source_doc,
               e.page_number AS source_page,
               type(r) AS relationship,
               r.evidence AS evidence,
               r.source_document AS edge_doc,
               r.page_number AS edge_page,
               coalesce(target.name, target.id) AS target,
               coalesce(target.label, labels(target)[0]) AS target_label,
               target.source_document AS target_doc,
               target.page_number AS target_page
        LIMIT 80
        """
        try:
            with self.driver.session(database=self.database) as session:
                result = session.run(query, lower_names=lower_names)
                nodes = []
                edges = []
                seen_nodes = set()

                for record in result:
                    src = record["source"]
                    tgt = record["target"]
                    rel = record["relationship"]

                    if src and src not in seen_nodes:
                        seen_nodes.add(src)
                        nodes.append({
                            "id": src,
                            "label": record["source_label"] or "Entity",
                            "source_document": record["source_doc"],
                            "page_number": record["source_page"],
                        })

                    if tgt and tgt not in seen_nodes:
                        seen_nodes.add(tgt)
                        nodes.append({
                            "id": tgt,
                            "label": record["target_label"] or "Node",
                            "source_document": record["target_doc"],
                            "page_number": record["target_page"],
                        })

                    if src and tgt and rel:
                        edges.append({
                            "source": src,
                            "target": tgt,
                            "relationship": rel,
                            "evidence": record["evidence"],
                            "source_document": record["edge_doc"],
                            "page_number": record["edge_page"],
                        })

                return {"nodes": nodes, "edges": edges}
        except Exception as e:
            logger.error("Failed to query Neo4j subgraph (error type: %s).", type(e).__name__)
            return {"nodes": [], "edges": []}

    def get_graph_overview(
        self,
        query_entity: str = "",
        entity_type: str = "",
        source_document: str = "",
        limit: int = 120,
    ) -> Dict[str, Any]:
        """Return real Entities & typed relationships from Neo4j (or fallback) with optional filters."""
        self.ensure_connected()
        if self._fallback_mode or self.driver is None:
            return self._fallback_graph_overview(
                query_entity=query_entity,
                entity_type=entity_type,
                source_document=source_document,
                limit=limit,
            )

        q_entity = (query_entity or "").strip().lower()
        q_type = (entity_type or "").strip().upper()
        q_doc = (source_document or "").strip()

        edge_cypher = """
        MATCH (s:Entity)-[r]->(t:Entity)
        WHERE ($q_doc = '' OR r.source_document = $q_doc OR s.source_document = $q_doc OR t.source_document = $q_doc)
          AND ($q_type = '' OR toUpper(coalesce(s.label, 'CONCEPT')) = $q_type OR toUpper(coalesce(t.label, 'CONCEPT')) = $q_type)
          AND ($q_entity = '' OR toLower(s.name) CONTAINS $q_entity OR toLower(t.name) CONTAINS $q_entity OR toLower(type(r)) CONTAINS $q_entity)
        RETURN s.name AS source,
               coalesce(s.label, 'CONCEPT') AS source_label,
               s.source_document AS source_doc,
               s.page_number AS source_page,
               type(r) AS relationship,
               r.evidence AS evidence,
               coalesce(r.source_document, s.source_document) AS edge_doc,
               r.page_number AS edge_page,
               t.name AS target,
               coalesce(t.label, 'CONCEPT') AS target_label,
               t.source_document AS target_doc,
               t.page_number AS target_page
        ORDER BY coalesce(r.weight, 1.0) DESC
        LIMIT $limit
        """

        node_cypher = """
        MATCH (e:Entity)
        WHERE ($q_doc = '' OR e.source_document = $q_doc)
          AND ($q_type = '' OR toUpper(coalesce(e.label, 'CONCEPT')) = $q_type)
          AND ($q_entity = '' OR toLower(e.name) CONTAINS $q_entity)
        RETURN e.name AS id,
               coalesce(e.label, 'CONCEPT') AS label,
               e.source_document AS source_document,
               e.page_number AS page_number
        LIMIT $limit
        """

        meta_cypher = """
        MATCH (e:Entity)
        WITH collect(DISTINCT coalesce(e.label, 'CONCEPT')) AS elabels,
             collect(DISTINCT e.source_document) AS edocs
        OPTIONAL MATCH ()-[r]->()
        RETURN elabels, edocs, collect(DISTINCT r.source_document) AS rdocs
        """

        try:
            with self.driver.session(database=self.database) as session:
                nodes_map: Dict[str, Dict[str, Any]] = {}
                edges: List[Dict[str, Any]] = []
                seen_edges = set()

                for rec in session.run(edge_cypher, q_entity=q_entity, q_type=q_type, q_doc=q_doc, limit=limit):
                    src = rec["source"]
                    tgt = rec["target"]
                    rel = rec["relationship"]
                    if src and src not in nodes_map:
                        nodes_map[src] = {
                            "id": src,
                            "label": rec["source_label"] or "CONCEPT",
                            "source_document": rec["source_doc"],
                            "page_number": rec["source_page"],
                        }
                    if tgt and tgt not in nodes_map:
                        nodes_map[tgt] = {
                            "id": tgt,
                            "label": rec["target_label"] or "CONCEPT",
                            "source_document": rec["target_doc"],
                            "page_number": rec["target_page"],
                        }
                    ek = (src, rel, tgt)
                    if src and tgt and rel and ek not in seen_edges:
                        seen_edges.add(ek)
                        edges.append({
                            "source": src,
                            "target": tgt,
                            "relationship": rel,
                            "evidence": rec["evidence"],
                            "source_document": rec["edge_doc"],
                            "page_number": rec["edge_page"],
                        })

                # Also include connected Entity nodes if edges are sparse or none matched directly
                if not nodes_map or len(nodes_map) < 12:
                    for rec in session.run(node_cypher, q_entity=q_entity, q_type=q_type, q_doc=q_doc, limit=limit):
                        eid = rec["id"]
                        if eid and eid not in nodes_map:
                            nodes_map[eid] = {
                                "id": eid,
                                "label": rec["label"] or "CONCEPT",
                                "source_document": rec["source_document"],
                                "page_number": rec["page_number"],
                            }

                meta_rec = session.run(meta_cypher).single()
                raw_docs = []
                raw_types = []
                if meta_rec:
                    raw_types = sorted({t for t in (meta_rec["elabels"] or []) if t})
                    raw_docs = sorted({d for d in ((meta_rec["edocs"] or []) + (meta_rec["rdocs"] or [])) if d})

                return {
                    "nodes": list(nodes_map.values()),
                    "edges": edges,
                    "source_documents": raw_docs,
                    "entity_types": raw_types,
                    "source": f"neo4j:{self.database}",
                }
        except Exception as e:
            logger.error("Failed to fetch Neo4j graph overview (error type: %s).", type(e).__name__)
            self._close_driver_silently()
            self._fallback_mode = True
            return {"nodes": [], "edges": [], "source_documents": [], "entity_types": [], "source": "neo4j:error"}

    def _fallback_batch_insert(self, relationships_dict: Dict[str, List[Dict[str, Any]]]) -> None:
        """Store nodes and edges in memory when Neo4j is offline."""
        for rel_type, rel_list in relationships_dict.items():
            for item in rel_list:
                src_label = item.get("source_label") or item.get("source_type", "CONCEPT")
                tgt_label = item.get("entity_label") or item.get("target_label") or item.get("target_type", "CONCEPT")
                src_key = (item["source_type"], item["source_id"])
                tgt_key = (item["target_type"], item["target_id"])

                self.nodes[src_key] = {
                    "type": item["source_type"],
                    "label": src_label,
                    "id": item["source_id"],
                    "source_document": item.get("source_document"),
                    "page_number": item.get("page_number"),
                }
                self.nodes[tgt_key] = {
                    "type": item["target_type"],
                    "label": tgt_label,
                    "id": item["target_id"],
                    "source_document": item.get("source_document"),
                    "page_number": item.get("page_number"),
                }

                self.edges.append({
                    "source": item["source_id"],
                    "target": item["target_id"],
                    "relationship": item.get("rel_type") or rel_type,
                    "evidence": item.get("evidence"),
                    "source_document": item.get("source_document"),
                    "page_number": item.get("page_number"),
                })
        logger.info(f"Fallback graph now contains {len(self.nodes)} nodes and {len(self.edges)} edges.")

    def _fallback_graph_overview(
        self,
        query_entity: str = "",
        entity_type: str = "",
        source_document: str = "",
        limit: int = 120,
    ) -> Dict[str, Any]:
        """Return edge-first overview from in-memory fallback graph store."""
        q_entity = (query_entity or "").strip().lower()
        q_type = (entity_type or "").strip().upper()
        q_doc = (source_document or "").strip()

        entity_nodes = [
            {
                "id": n["id"],
                "label": n.get("label") or n["type"],
                "source_document": n.get("source_document"),
                "page_number": n.get("page_number"),
            }
            for (ntype, _), n in self.nodes.items()
            if ntype == "Entity"
        ]
        entity_by_id = {n["id"]: n for n in entity_nodes}
        all_types = sorted({n["label"] for n in entity_nodes if n.get("label")})
        all_docs = sorted({n["source_document"] for n in entity_nodes if n.get("source_document")})

        structural_rels = {"CONTAINS", "MENTIONS", "BELONGS_TO", "HAS_KEYWORD"}
        filtered_edges: List[Dict[str, Any]] = []
        seen_edges = set()
        nodes_map: Dict[str, Dict[str, Any]] = {}

        for e in self.edges:
            rel = e.get("relationship", "")
            src_id = e.get("source")
            tgt_id = e.get("target")
            if rel in structural_rels or src_id not in entity_by_id or tgt_id not in entity_by_id:
                continue
            src_node = entity_by_id[src_id]
            tgt_node = entity_by_id[tgt_id]
            if q_doc and not (
                e.get("source_document") == q_doc
                or src_node.get("source_document") == q_doc
                or tgt_node.get("source_document") == q_doc
            ):
                continue
            if q_type and not (
                (src_node.get("label") or "").upper() == q_type
                or (tgt_node.get("label") or "").upper() == q_type
            ):
                continue
            if q_entity and not (
                q_entity in src_id.lower()
                or q_entity in tgt_id.lower()
                or q_entity in rel.lower()
            ):
                continue

            ek = (src_id, rel, tgt_id)
            if ek in seen_edges:
                continue
            seen_edges.add(ek)
            filtered_edges.append(e)
            nodes_map[src_id] = src_node
            nodes_map[tgt_id] = tgt_node
            if len(filtered_edges) >= limit:
                break

        if len(nodes_map) < 12:
            for n in entity_nodes:
                if (
                    (not q_entity or q_entity in n["id"].lower())
                    and (not q_type or (n.get("label") or "").upper() == q_type)
                    and (not q_doc or n.get("source_document") == q_doc)
                ):
                    nodes_map.setdefault(n["id"], n)
                if len(nodes_map) >= min(limit, 30):
                    break

        return {
            "nodes": list(nodes_map.values()),
            "edges": filtered_edges,
            "source_documents": all_docs,
            "entity_types": all_types,
            "source": "memory-fallback",
        }

    def _fallback_query_subgraph(self, entity_names: List[str]) -> Dict[str, Any]:
        """Perform fallback memory graph search."""
        matched_nodes = [
            {"id": node_id, "label": ntype}
            for (ntype, node_id) in self.nodes.keys()
            if any(name.lower() in node_id.lower() for name in entity_names)
        ]
        matched_ids = {n["id"] for n in matched_nodes}
        matched_edges = [
            e for e in self.edges
            if e["source"] in matched_ids or e["target"] in matched_ids
        ]
        return {"nodes": matched_nodes, "edges": matched_edges}

    def close(self) -> None:
        """Close Neo4j connection driver."""
        if self.driver:
            self.driver.close()


if __name__ == "__main__":
    manager = Neo4jManager()
    print("Neo4jManager initialized. Fallback mode:", manager._fallback_mode)
