import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { getIndexedDocuments } from '../services/documentService';
import { listSessions, getSessionById, deleteSessionById } from '../services/chatService';

const AppContext = createContext();

const createWelcomeMessage = () => ({
  id: 'welcome-msg',
  sender: 'bot',
  isWelcome: true,
  answer:
    'Hi! Select one or more uploaded PDFs above (or search across your entire library) and ask me anything—summaries, multi-document comparisons, clear explanations, or follow-up questions.',
  citations: [],
});

const getInitialTheme = () => {
  try {
    const saved = window.localStorage.getItem('graphrag_theme');
    return saved === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
};

export const AppProvider = ({ children }) => {
  const [theme, setTheme] = useState(getInitialTheme);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    try {
      window.localStorage.setItem('graphrag_theme', theme);
    } catch {
      // Ignore storage errors cleanly
    }
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  };

  // User-facing retrieval & answer preferences
  const [settings, setSettings] = useState({
    topK: 5,
    alpha: 0.6,
    temperature: 0.2,
  });

  // Indexed documents available in the knowledge base
  const [uploadedDocuments, setUploadedDocuments] = useState([]);
  const [documentsLoading, setDocumentsLoading] = useState(true);
  const [documentsError, setDocumentsError] = useState(null);

  // Multi-document selection (empty = search all indexed documents)
  const [selectedDocuments, setSelectedDocuments] = useState([]);

  // Legacy single-doc helper kept synchronized cleanly for components referencing selectedDocument
  const selectedDocument = selectedDocuments.length === 1 ? selectedDocuments[0] : null;
  const setSelectedDocument = (doc) => {
    if (!doc) {
      setSelectedDocuments([]);
    } else {
      setSelectedDocuments([doc]);
    }
  };

  // Session-isolated conversations
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(() => `session_${Date.now().toString(36)}`);
  const [chatMessages, setChatMessages] = useState([createWelcomeMessage()]);

  // Real AI Chat query evaluations recorded during the current session
  const [queryHistory, setQueryHistory] = useState([]);

  const refreshDocuments = useCallback(async () => {
    setDocumentsLoading(true);
    setDocumentsError(null);
    try {
      const res = await getIndexedDocuments();
      if (Array.isArray(res?.documents)) {
        setUploadedDocuments(
          res.documents.map((doc) => ({
            id: doc.document_id || doc.filename,
            document_id: doc.document_id,
            filename: doc.filename,
            chunks_processed: doc.chunk_count,
            entities_extracted: doc.entities_extracted ?? null,
            upload_date: null,
            status: 'Indexed',
          }))
        );
      } else {
        throw new Error('The document listing response was invalid.');
      }
    } catch (error) {
      setDocumentsError(error.message || 'Could not load indexed documents.');
    } finally {
      setDocumentsLoading(false);
    }
  }, []);

  const refreshSessions = useCallback(async () => {
    try {
      const res = await listSessions();
      if (Array.isArray(res?.sessions)) {
        setSessions(res.sessions);
      }
    } catch {
      // Non-blocking if backend offline
    }
  }, []);

  useEffect(() => {
    refreshDocuments();
    refreshSessions();
  }, [refreshDocuments, refreshSessions]);

  const startNewSession = () => {
    const freshId = `session_${Date.now().toString(36)}`;
    setActiveSessionId(freshId);
    setChatMessages([createWelcomeMessage()]);
  };

  const loadSession = async (sessionId) => {
    try {
      const data = await getSessionById(sessionId);
      if (data && Array.isArray(data.messages)) {
        setActiveSessionId(sessionId);
        const mapped = data.messages.map((m, idx) => ({
          id: `hist-${sessionId}-${idx}`,
          sender: m.role === 'user' ? 'user' : 'bot',
          text: m.role === 'user' ? m.content : undefined,
          answer: m.role === 'assistant' ? m.content : undefined,
          citations: m.citations || [],
        }));
        setChatMessages(mapped.length > 0 ? mapped : [createWelcomeMessage()]);
      }
    } catch {
      // Ignore if missing
    }
  };

  const removeSession = async (sessionId) => {
    try {
      await deleteSessionById(sessionId);
      setSessions((prev) => prev.filter((s) => s.session_id !== sessionId));
      if (activeSessionId === sessionId) {
        startNewSession();
      }
    } catch {
      // Ignore if missing
    }
  };

  const addDocument = (docInfo) => {
    const newDoc = {
      id: docInfo.document_id || `doc-${Date.now()}`,
      document_id: docInfo.document_id || null,
      filename: docInfo.filename,
      chunks_processed: docInfo.chunks_processed || 0,
      entities_extracted:
        docInfo.neo4j_persisted === false
          ? null
          : (typeof docInfo.entities_extracted === 'number' ? docInfo.entities_extracted : null),
      upload_date: new Date().toISOString(),
      status: 'Indexed',
    };
    setUploadedDocuments((prev) => {
      const filtered = prev.filter((d) => d.filename !== newDoc.filename);
      return [newDoc, ...filtered];
    });
    setSelectedDocuments([
      {
        document_id: newDoc.document_id,
        filename: newDoc.filename,
      },
    ]);
  };

  const recordQueryResult = (result) => {
    if (!result || typeof result.trust_score !== 'number') return;
    setQueryHistory((prev) => [
      {
        id: result.id || `query-${Date.now()}`,
        query: result.query,
        trust_score: result.trust_score,
        trust_percentage: result.trust_percentage,
        confidence_level: result.confidence_level,
        trust_breakdown: result.trust_breakdown,
        citations_count: (result.citations || []).length,
        timestamp: new Date().toISOString(),
      },
      ...prev,
    ]);
  };

  return (
    <AppContext.Provider
      value={{
        theme,
        setTheme,
        toggleTheme,
        settings,
        setSettings,
        uploadedDocuments,
        documentsLoading,
        documentsError,
        refreshDocuments,
        addDocument,
        selectedDocument,
        setSelectedDocument,
        selectedDocuments,
        setSelectedDocuments,
        sessions,
        activeSessionId,
        refreshSessions,
        startNewSession,
        loadSession,
        removeSession,
        chatMessages,
        setChatMessages,
        queryHistory,
        recordQueryResult,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
};
