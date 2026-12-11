import React, { useState, useRef, useEffect } from 'react';
import { MessageSquare, Plus, Sparkles, FileText, Check, ChevronDown, X } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { askQuestion } from '../services/chatService';
import { ChatMessage } from '../components/ChatMessage/ChatMessage';
import { ChatInput } from '../components/ChatInput/ChatInput';
import { ErrorCard } from '../components/ErrorState/ErrorCard';

export const AIChat = () => {
  const {
    recordQueryResult,
    uploadedDocuments,
    selectedDocuments,
    setSelectedDocuments,
    activeSessionId,
    refreshSessions,
    startNewSession,
    chatMessages,
    setChatMessages,
  } = useApp();

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [docMenuOpen, setDocMenuOpen] = useState(false);
  const [activeCitation, setActiveCitation] = useState(null);

  const messagesEndRef = useRef(null);
  const docMenuRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [chatMessages, loading]);

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (docMenuRef.current && !docMenuRef.current.contains(event.target)) {
        setDocMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const toggleDocSelection = (doc) => {
    setSelectedDocuments((prev) => {
      const exists = prev.some((d) => d.filename === doc.filename);
      if (exists) {
        return prev.filter((d) => d.filename !== doc.filename);
      }
      return [...prev, { document_id: doc.document_id || null, filename: doc.filename }];
    });
  };

  const handleSendMessage = async (queryText, topK, alpha) => {
    const activeDocIds = selectedDocuments.map((d) => d.document_id).filter(Boolean);
    const activeFilenames = selectedDocuments.map((d) => d.filename).filter(Boolean);
    const activeScopeKey = activeFilenames.slice().sort().join('|') || 'ALL';

    const userMsg = {
      id: `user-${Date.now()}`,
      sender: 'user',
      text: queryText,
      scopeKey: activeScopeKey,
    };

    const recentHistory = chatMessages
      .filter((m) => !m.isWelcome && (m.scopeKey || activeScopeKey) === activeScopeKey)
      .slice(-6)
      .map((m) => ({
        role: m.sender === 'user' ? 'user' : 'assistant',
        content: m.sender === 'user' ? m.text : m.answer || '',
      }));

    setChatMessages((prev) => [...prev, userMsg]);
    setLoading(true);
    setError(null);

    try {
      const response = await askQuestion(
        queryText,
        topK,
        alpha,
        activeDocIds.length === 1 ? activeDocIds[0] : null,
        activeFilenames.length === 1 ? activeFilenames[0] : null,
        recentHistory,
        {
          documentIds: activeDocIds.length > 0 ? activeDocIds : undefined,
          filenames: activeFilenames.length > 0 ? activeFilenames : undefined,
          sessionId: activeSessionId,
        }
      );

      const botMsg = {
        id: `bot-${Date.now()}`,
        sender: 'bot',
        query: response.query,
        answer: response.answer,
        markdown_response: response.markdown_response,
        trust_score: response.trust_score,
        trust_percentage: response.trust_percentage,
        confidence_level: response.confidence_level,
        trust_breakdown: response.trust_breakdown,
        citations: response.citations || [],
        sources: response.sources || [],
        conflict_resolution: response.conflict_resolution || {},
        processing_time_ms: response.processing_time_ms,
        scopeKey: activeScopeKey,
      };

      setChatMessages((prev) => [...prev, botMsg]);
      recordQueryResult(botMsg);
      refreshSessions();
    } catch (err) {
      setError(err.message || 'Unable to generate an answer right now. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const selectionSummary =
    selectedDocuments.length === 0
      ? 'All Indexed Documents'
      : selectedDocuments.length === 1
      ? selectedDocuments[0].filename
      : `${selectedDocuments.length} PDFs Selected`;

  return (
    <div className="flex flex-col h-[calc(100vh-7.5rem)] max-w-4xl mx-auto">
      {/* Top Workspace Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-[var(--border-color)] shrink-0">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2">
            <MessageSquare className="w-5 h-5 text-[var(--accent-primary)]" />
            AI Document Assistant
          </h2>
          <p className="text-xs text-[var(--text-secondary)] mt-0.5">
            {selectedDocuments.length === 0
              ? 'Searching across all indexed documents with conversational session memory'
              : `Grounded on: ${selectedDocuments.map((d) => d.filename).join(', ')}`}
          </p>
        </div>

        <div className="flex items-center gap-2">
          {/* Multi-Document Selector Dropdown */}
          <div className="relative" ref={docMenuRef}>
            <button
              type="button"
              onClick={() => setDocMenuOpen((o) => !o)}
              className="px-3 py-2 rounded-xl btn-secondary text-xs font-medium flex items-center gap-2 max-w-[260px]"
              aria-label="Select Documents"
            >
              <FileText className="w-3.5 h-3.5 text-[var(--accent-primary)] shrink-0" />
              <span className="truncate">{selectionSummary}</span>
              <ChevronDown className="w-3.5 h-3.5 text-[var(--text-secondary)] shrink-0" />
            </button>

            {docMenuOpen && (
              <div className="absolute right-0 mt-2 w-72 rounded-2xl glass-panel p-2 z-30 shadow-lg space-y-1">
                <button
                  type="button"
                  onClick={() => {
                    setSelectedDocuments([]);
                    setDocMenuOpen(false);
                  }}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-xl text-xs transition-colors ${
                    selectedDocuments.length === 0
                      ? 'bg-[var(--accent-soft)] text-[var(--accent-primary)] font-semibold'
                      : 'text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
                  }`}
                >
                  <span>All Indexed Documents</span>
                  {selectedDocuments.length === 0 && <Check className="w-3.5 h-3.5" />}
                </button>

                <div className="border-t border-[var(--border-color)] my-1" />

                <div className="max-h-56 overflow-y-auto space-y-0.5">
                  {uploadedDocuments.map((doc) => {
                    const checked = selectedDocuments.some((d) => d.filename === doc.filename);
                    return (
                      <button
                        key={doc.filename}
                        type="button"
                        onClick={() => toggleDocSelection(doc)}
                        className={`w-full flex items-center justify-between gap-2 px-3 py-2 rounded-xl text-xs text-left transition-colors ${
                          checked
                            ? 'bg-[var(--accent-soft)] text-[var(--accent-primary)] font-semibold'
                            : 'text-[var(--text-primary)] hover:bg-[var(--bg-hover)]'
                        }`}
                      >
                        <span className="truncate flex-1">{doc.filename}</span>
                        {checked && <Check className="w-3.5 h-3.5 shrink-0" />}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={() => {
              startNewSession();
              setError(null);
            }}
            className="px-3 py-2 rounded-xl btn-secondary text-xs font-semibold flex items-center gap-1.5"
            title="New Chat"
          >
            <Plus className="w-4 h-4 text-[var(--accent-primary)]" />
            <span className="hidden sm:inline">New Chat</span>
          </button>
        </div>
      </div>

      {/* Selected Multiple Documents Chips */}
      {selectedDocuments.length > 1 && (
        <div className="flex flex-wrap items-center gap-1.5 pt-3 shrink-0">
          {selectedDocuments.map((doc) => (
            <span
              key={doc.filename}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-[var(--accent-soft)] text-[var(--accent-primary)] border border-[var(--accent-border)]"
            >
              <span className="truncate max-w-[180px]">{doc.filename}</span>
              <button
                type="button"
                onClick={() => toggleDocSelection(doc)}
                className="hover:opacity-75"
                aria-label={`Remove ${doc.filename}`}
              >
                <X className="w-3 h-3" />
              </button>
            </span>
          ))}
        </div>
      )}

      {/* Messages Thread Container */}
      <div className="flex-1 overflow-y-auto py-4 px-1 space-y-2">
        {chatMessages.map((msg) => (
          <ChatMessage
            key={msg.id}
            message={msg}
            onCitationClick={(cit) => setActiveCitation(cit)}
          />
        ))}

        {loading && (
          <div className="flex gap-3.5 my-5">
            <div className="w-8 h-8 rounded-full bg-[var(--accent-soft)] border border-[var(--accent-border)] flex items-center justify-center text-[var(--accent-primary)] shrink-0">
              <Sparkles className="w-4 h-4 animate-pulse" />
            </div>
            <div className="glass-panel rounded-2xl px-4 py-3 text-xs text-[var(--text-secondary)] flex items-center gap-2.5">
              <span className="inline-flex gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-[var(--accent-primary)] animate-bounce" />
                <span className="w-1.5 h-1.5 rounded-full bg-[var(--accent-primary)] animate-bounce [animation-delay:150ms]" />
                <span className="w-1.5 h-1.5 rounded-full bg-[var(--accent-primary)] animate-bounce [animation-delay:300ms]" />
              </span>
              <span>Reading your documents and crafting a response...</span>
            </div>
          </div>
        )}

        {error && <ErrorCard title="Unable to Process Question" message={error} />}

        <div ref={messagesEndRef} />
      </div>

      {/* Clickable Citation Preview Modal */}
      {activeCitation && (
        <div
          className="fixed inset-0 z-50 bg-gray-900/35 flex items-center justify-center p-4"
          onClick={() => setActiveCitation(null)}
        >
          <div
            className="glass-panel rounded-2xl p-5 max-w-md w-full space-y-3 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-[var(--border-color)] pb-2.5">
              <h3 className="font-bold text-sm text-[var(--text-primary)] flex items-center gap-2">
                <FileText className="w-4 h-4 text-[var(--accent-primary)]" />
                Source Reference Details
              </h3>
              <button
                type="button"
                onClick={() => setActiveCitation(null)}
                className="p-1 rounded-lg hover:bg-[var(--bg-hover)] text-[var(--text-secondary)]"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="text-xs space-y-2 text-[var(--text-secondary)]">
              <p>
                <strong className="text-[var(--text-primary)]">Document:</strong> {activeCitation.source_file}
              </p>
              {activeCitation.page_number && (
                <p>
                  <strong className="text-[var(--text-primary)]">Page:</strong> {activeCitation.page_number}
                </p>
              )}
              <p>
                <strong className="text-[var(--text-primary)]">Relevance Score:</strong>{' '}
                {Math.round((activeCitation.relevance_score || 0) * 100)}%
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Sticky Bottom Input Bar */}
      <div className="pt-2.5 border-t border-[var(--border-color)] shrink-0">
        <ChatInput onSendMessage={handleSendMessage} loading={loading} />
      </div>
    </div>
  );
};
