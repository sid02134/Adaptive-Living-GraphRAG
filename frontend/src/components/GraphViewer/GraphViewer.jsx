import React, { useState, useEffect, useRef } from 'react';
import { Search, ZoomIn, ZoomOut, RotateCcw, Maximize2, Minimize2, Filter, Network, GitCommit } from 'lucide-react';
import { EmptyState } from '../EmptyState/EmptyState';

export const GraphViewer = ({ data, onNodeSelect }) => {
  const [nodes, setNodes] = useState([]);
  const [edges, setEdges] = useState([]);
  const [selectedNode, setSelectedNode] = useState(null);
  const [selectedEdge, setSelectedEdge] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('ALL');
  const [selectedDoc, setSelectedDoc] = useState('ALL');
  const [zoomLevel, setZoomLevel] = useState(1);
  const [pan, setPan] = useState({ x: 0, y: 0 });
  const [isPanning, setIsPanning] = useState(false);
  const [panStart, setPanStart] = useState({ x: 0, y: 0 });
  const [draggingNodeId, setDraggingNodeId] = useState(null);
  const [isFullscreen, setIsFullscreen] = useState(false);

  const svgRef = useRef(null);

  useEffect(() => {
    const rawNodes = data?.nodes || [];
    const rawEdges = data?.edges || [];
    if (rawNodes.length === 0) {
      setNodes([]);
      setEdges([]);
      return;
    }

    const width = 900;
    const height = 560;
    const centerX = width / 2;
    const centerY = height / 2;
    const count = rawNodes.length;
    const baseRadius = Math.min(width, height) * (count > 20 ? 0.41 : 0.33);

    // Deterministic circular seed followed by gentle force-repulsion to prevent label/node overlap
    const positioned = rawNodes.map((n, idx) => {
      const angle = (idx / count) * 2 * Math.PI;
      const ringFactor = count > 18 && idx % 2 === 1 ? 0.65 : 1.0;
      return {
        ...n,
        x: centerX + baseRadius * ringFactor * Math.cos(angle),
        y: centerY + baseRadius * ringFactor * Math.sin(angle),
        category: n.label || 'CONCEPT',
      };
    });

    const nodeById = new Map(positioned.map((n) => [n.id, n]));
    for (let iter = 0; iter < 35; iter += 1) {
      for (let i = 0; i < positioned.length; i += 1) {
        for (let j = i + 1; j < positioned.length; j += 1) {
          const a = positioned[i];
          const b = positioned[j];
          const dx = b.x - a.x;
          const dy = b.y - a.y;
          const dist = Math.hypot(dx, dy) || 1;
          const minDist = 110;
          if (dist < minDist) {
            const push = (minDist - dist) * 0.28;
            const ux = dx / dist;
            const uy = dy / dist;
            a.x -= ux * push;
            a.y -= uy * push;
            b.x += ux * push;
            b.y += uy * push;
          }
        }
      }
      // Pull connected pairs gently closer and keep inside canvas bounds
      rawEdges.forEach((e) => {
        const src = nodeById.get(e.source);
        const tgt = nodeById.get(e.target);
        if (!src || !tgt) return;
        const dx = tgt.x - src.x;
        const dy = tgt.y - src.y;
        const dist = Math.hypot(dx, dy) || 1;
        if (dist > 170) {
          const pull = (dist - 170) * 0.05;
          src.x += (dx / dist) * pull;
          src.y += (dy / dist) * pull;
          tgt.x -= (dx / dist) * pull;
          tgt.y -= (dy / dist) * pull;
        }
      });
      positioned.forEach((n) => {
        n.x = Math.max(70, Math.min(width - 70, n.x));
        n.y = Math.max(55, Math.min(height - 55, n.y));
      });
    }

    setNodes(positioned);
    setEdges(rawEdges);
    setSelectedNode(null);
    setSelectedEdge(null);
  }, [data]);

  const categories = ['ALL', ...new Set(nodes.map((n) => n.category || 'CONCEPT'))];
  const docs = [
    'ALL',
    ...new Set([
      ...nodes.map((n) => n.source_document).filter(Boolean),
      ...edges.map((e) => e.source_document).filter(Boolean),
    ]),
  ];

  const filteredNodes = nodes.filter((n) => {
    const matchesSearch = n.id.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesCategory = selectedCategory === 'ALL' || n.category === selectedCategory;
    const matchesDoc = selectedDoc === 'ALL' || n.source_document === selectedDoc;
    return matchesSearch && matchesCategory && matchesDoc;
  });

  const filteredNodeIds = new Set(filteredNodes.map((n) => n.id));
  const filteredEdges = edges.filter(
    (e) =>
      filteredNodeIds.has(e.source) &&
      filteredNodeIds.has(e.target) &&
      (selectedDoc === 'ALL' || !e.source_document || e.source_document === selectedDoc)
  );

  const clientToSvgCoords = (clientX, clientY) => {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect) return { x: 0, y: 0 };
    const scaleX = 900 / rect.width;
    const scaleY = 560 / rect.height;
    return {
      x: ((clientX - rect.left) * scaleX - pan.x) / zoomLevel,
      y: ((clientY - rect.top) * scaleY - pan.y) / zoomLevel,
    };
  };

  const handleCanvasMouseDown = (e) => {
    if (e.target === svgRef.current || e.target.tagName === 'svg') {
      setIsPanning(true);
      setPanStart({ x: e.clientX - pan.x, y: e.clientY - pan.y });
    }
  };

  const handleCanvasMouseMove = (e) => {
    if (draggingNodeId) {
      const coords = clientToSvgCoords(e.clientX, e.clientY);
      setNodes((prev) =>
        prev.map((n) => (n.id === draggingNodeId ? { ...n, x: coords.x, y: coords.y } : n))
      );
    } else if (isPanning) {
      setPan({ x: e.clientX - panStart.x, y: e.clientY - panStart.y });
    }
  };

  const handleCanvasMouseUp = () => {
    setIsPanning(false);
    setDraggingNodeId(null);
  };

  const resetView = () => {
    setZoomLevel(1);
    setPan({ x: 0, y: 0 });
    setSelectedNode(null);
    setSelectedEdge(null);
    setSearchQuery('');
    setSelectedCategory('ALL');
    setSelectedDoc('ALL');
  };

  const getNodeColor = (label) => {
    switch (label?.toUpperCase()) {
      case 'CONCEPT':
        return { bg: '#DBEAFE', border: '#2563EB', text: '#1E3A8A' };
      case 'TECHNOLOGY':
        return { bg: '#E0F2FE', border: '#0284C7', text: '#0C4A6E' };
      case 'DATABASE':
        return { bg: '#EDE9FE', border: '#7C3AED', text: '#4C1D95' };
      case 'MODEL':
        return { bg: '#DCFCE7', border: '#16A34A', text: '#14532D' };
      case 'ORGANIZATION':
        return { bg: '#FEF3C7', border: '#D97706', text: '#78350F' };
      case 'PERSON':
        return { bg: '#FCE7F3', border: '#DB2777', text: '#831843' };
      default:
        return { bg: '#F3F4F6', border: '#4B5563', text: '#111827' };
    }
  };

  if (!data || nodes.length === 0) {
    return (
      <EmptyState
        title="No Knowledge Graph data available yet"
        message="Upload a PDF document or click Extract Graph from PDFs above to populate real Neo4j entities and relationships."
        icon={Network}
      />
    );
  }

  return (
    <div
      className={`glass-panel rounded-2xl overflow-hidden flex flex-col relative transition-all ${
        isFullscreen ? 'fixed inset-0 z-50 rounded-none bg-[var(--bg-main)]' : 'h-[620px]'
      }`}
    >
      {/* Top Toolbar */}
      <div className="p-3.5 bg-[var(--bg-secondary)] border-b border-[var(--border-color)] flex flex-wrap items-center justify-between gap-2.5 z-10">
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-[var(--text-secondary)] absolute left-3 top-2" />
            <input
              type="text"
              placeholder="Search entities..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="app-input rounded-xl pl-9 pr-3 py-1.5 text-xs w-44"
            />
          </div>

          <div className="flex items-center gap-1">
            <Filter className="w-3.5 h-3.5 text-[var(--text-secondary)]" />
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              aria-label="Filter by Entity Type"
              className="app-input rounded-xl px-2.5 py-1.5 text-xs"
            >
              {categories.map((cat) => (
                <option key={cat} value={cat}>
                  Type: {cat}
                </option>
              ))}
            </select>
          </div>

          {docs.length > 1 && (
            <select
              value={selectedDoc}
              onChange={(e) => setSelectedDoc(e.target.value)}
              aria-label="Filter by Source Document"
              className="app-input rounded-xl px-2.5 py-1.5 text-xs max-w-[180px]"
            >
              {docs.map((docName) => (
                <option key={docName} value={docName}>
                  {docName === 'ALL' ? 'All Documents' : docName}
                </option>
              ))}
            </select>
          )}
        </div>

        <div className="flex items-center gap-1.5 text-xs">
          <button
            type="button"
            onClick={() => setZoomLevel((z) => Math.min(z + 0.2, 2.5))}
            className="p-1.5 rounded-lg btn-secondary"
            title="Zoom In"
          >
            <ZoomIn className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => setZoomLevel((z) => Math.max(z - 0.2, 0.4))}
            className="p-1.5 rounded-lg btn-secondary"
            title="Zoom Out"
          >
            <ZoomOut className="w-4 h-4" />
          </button>
          <button type="button" onClick={resetView} className="p-1.5 rounded-lg btn-secondary" title="Reset View">
            <RotateCcw className="w-4 h-4" />
          </button>
          <button
            type="button"
            onClick={() => setIsFullscreen(!isFullscreen)}
            className="p-1.5 rounded-lg btn-secondary"
            title="Toggle Fullscreen"
          >
            {isFullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {/* Interactive SVG Canvas Area */}
      <div
        className="flex-1 relative cursor-grab active:cursor-grabbing overflow-hidden"
        style={{ backgroundColor: 'var(--graph-canvas)' }}
        onMouseDown={handleCanvasMouseDown}
        onMouseMove={handleCanvasMouseMove}
        onMouseUp={handleCanvasMouseUp}
        onMouseLeave={handleCanvasMouseUp}
      >
        <svg ref={svgRef} width="100%" height="100%" viewBox="0 0 900 560" className="w-full h-full select-none">
          <defs>
            <marker
              id="kg-arrow"
              viewBox="0 0 10 10"
              refX="24"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--graph-edge)" />
            </marker>
          </defs>

          <g transform={`translate(${pan.x}, ${pan.y}) scale(${zoomLevel})`}>
            {/* Directed Relationship Edges */}
            {filteredEdges.map((edge, idx) => {
              const sourceNode = nodes.find((n) => n.id === edge.source);
              const targetNode = nodes.find((n) => n.id === edge.target);
              if (!sourceNode || !targetNode) return null;

              const midX = (sourceNode.x + targetNode.x) / 2;
              const midY = (sourceNode.y + targetNode.y) / 2;
              const isEdgeSelected =
                selectedEdge &&
                selectedEdge.source === edge.source &&
                selectedEdge.target === edge.target &&
                selectedEdge.relationship === edge.relationship;

              return (
                <g
                  key={`${edge.source}-${edge.relationship}-${edge.target}-${idx}`}
                  className="cursor-pointer"
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedEdge(edge);
                    setSelectedNode(null);
                  }}
                >
                  <line
                    x1={sourceNode.x}
                    y1={sourceNode.y}
                    x2={targetNode.x}
                    y2={targetNode.y}
                    stroke={isEdgeSelected ? 'var(--accent-primary)' : 'var(--graph-edge)'}
                    strokeWidth={isEdgeSelected ? '2.5' : '1.6'}
                    markerEnd="url(#kg-arrow)"
                  />
                  <rect
                    x={midX - 38}
                    y={midY - 9}
                    width="76"
                    height="15"
                    rx="4"
                    fill="var(--bg-card)"
                    stroke={isEdgeSelected ? 'var(--accent-primary)' : 'var(--border-color)'}
                    strokeWidth="1"
                  />
                  <text
                    x={midX}
                    y={midY + 2}
                    fill="var(--graph-subtext)"
                    fontSize="8.5"
                    fontWeight="600"
                    fontFamily="monospace"
                    textAnchor="middle"
                  >
                    {edge.relationship}
                  </text>
                </g>
              );
            })}

            {/* Entity Nodes */}
            {filteredNodes.map((node) => {
              const isSelected = selectedNode?.id === node.id;
              const style = getNodeColor(node.category);

              return (
                <g
                  key={node.id}
                  transform={`translate(${node.x}, ${node.y})`}
                  onMouseDown={(e) => {
                    e.stopPropagation();
                    setDraggingNodeId(node.id);
                  }}
                  onClick={(e) => {
                    e.stopPropagation();
                    setSelectedNode(node);
                    setSelectedEdge(null);
                    if (onNodeSelect) onNodeSelect(node);
                  }}
                  className="cursor-pointer"
                >
                  <circle
                    r={isSelected ? 22 : 18}
                    fill={style.bg}
                    stroke={isSelected ? 'var(--accent-primary)' : style.border}
                    strokeWidth={isSelected ? 3 : 2}
                  />
                  <text
                    y={30}
                    textAnchor="middle"
                    fill="var(--graph-label)"
                    fontSize="11"
                    fontWeight="600"
                    fontFamily="sans-serif"
                    className="pointer-events-none"
                  >
                    {node.id.length > 22 ? `${node.id.slice(0, 20)}...` : node.id}
                  </text>
                  <text
                    y={41}
                    textAnchor="middle"
                    fill="var(--graph-subtext)"
                    fontSize="8.5"
                    fontFamily="monospace"
                    className="pointer-events-none"
                  >
                    [{node.category}]
                  </text>
                </g>
              );
            })}
          </g>
        </svg>

        {/* Legend & Drag Hint */}
        <div className="absolute left-3 bottom-3 px-3 py-1.5 rounded-xl glass-panel text-[11px] text-[var(--text-secondary)]">
          Drag nodes to reposition &bull; Click any node or edge to inspect properties and evidence
        </div>

        {/* Selected Node Details Drawer */}
        {selectedNode && (
          <div className="absolute right-4 top-4 w-76 glass-panel p-4 rounded-xl z-20 text-xs shadow-lg space-y-2.5">
            <div className="flex items-center justify-between pb-2 border-b border-[var(--border-color)]">
              <span className="font-bold text-[var(--text-primary)] flex items-center gap-1.5">
                <Network className="w-4 h-4 text-[var(--accent-primary)]" />
                Entity Details
              </span>
              <button
                type="button"
                onClick={() => setSelectedNode(null)}
                className="text-[var(--text-secondary)] hover:text-[var(--text-primary)] font-bold"
              >
                ✕
              </button>
            </div>

            <div>
              <span className="text-[10px] text-[var(--text-secondary)] uppercase font-semibold">Entity</span>
              <p className="font-bold text-sm text-[var(--accent-primary)] font-mono">{selectedNode.id}</p>
            </div>

            <div className="flex flex-wrap gap-2">
              <span className="px-2 py-0.5 rounded bg-[var(--accent-soft)] text-[var(--accent-primary)] border border-[var(--accent-border)] font-semibold">
                {selectedNode.category}
              </span>
              {selectedNode.source_document && (
                <span className="px-2 py-0.5 rounded surface-secondary text-[var(--text-primary)]">
                  {selectedNode.source_document}
                  {selectedNode.page_number ? `, p. ${selectedNode.page_number}` : ''}
                </span>
              )}
            </div>

            <div>
              <span className="text-[10px] text-[var(--text-secondary)] uppercase font-semibold">
                Connected Relationships
              </span>
              <div className="mt-1 space-y-1 max-h-36 overflow-y-auto">
                {edges
                  .filter((e) => e.source === selectedNode.id || e.target === selectedNode.id)
                  .map((e, idx) => (
                    <div
                      key={idx}
                      onClick={() => {
                        setSelectedEdge(e);
                        setSelectedNode(null);
                      }}
                      className="p-2 rounded-lg surface-secondary hover:bg-[var(--bg-hover)] text-[11px] font-mono text-[var(--text-primary)] cursor-pointer"
                    >
                      {e.source} ➔ <strong className="text-[var(--accent-primary)]">{e.relationship}</strong> ➔{' '}
                      {e.target}
                    </div>
                  ))}
              </div>
            </div>
          </div>
        )}

        {/* Selected Edge & Supporting Evidence Drawer */}
        {selectedEdge && (
          <div className="absolute right-4 top-4 w-80 glass-panel p-4 rounded-xl z-20 text-xs shadow-lg space-y-2.5">
            <div className="flex items-center justify-between pb-2 border-b border-[var(--border-color)]">
              <span className="font-bold text-[var(--text-primary)] flex items-center gap-1.5">
                <GitCommit className="w-4 h-4 text-[var(--accent-primary)]" />
                Relationship Evidence
              </span>
              <button
                type="button"
                onClick={() => setSelectedEdge(null)}
                className="text-[var(--text-secondary)] hover:text-[var(--text-primary)] font-bold"
              >
                ✕
              </button>
            </div>

            <div className="p-2.5 rounded-xl surface-secondary font-mono text-[11px] text-[var(--text-primary)]">
              {selectedEdge.source} ➔{' '}
              <strong className="text-[var(--accent-primary)]">{selectedEdge.relationship}</strong> ➔{' '}
              {selectedEdge.target}
            </div>

            {selectedEdge.source_document && (
              <p className="text-[11px] text-[var(--text-secondary)]">
                <strong className="text-[var(--text-primary)]">Source:</strong> {selectedEdge.source_document}
                {selectedEdge.page_number ? ` (Page ${selectedEdge.page_number})` : ''}
              </p>
            )}

            <div>
              <span className="text-[10px] text-[var(--text-secondary)] uppercase font-semibold">
                Supporting Sentence
              </span>
              <p className="mt-1 p-2.5 rounded-lg bg-[var(--bg-secondary)] border border-[var(--border-color)] text-[var(--text-primary)] leading-relaxed">
                {selectedEdge.evidence || 'Extracted directly from uploaded document text.'}
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
