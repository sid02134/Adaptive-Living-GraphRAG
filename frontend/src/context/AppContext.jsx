import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { getIndexedDocuments } from '../services/documentService';

const AppContext = createContext();

const createWelcomeMessage = () => ({
  id: 'welcome-msg',
  sender: 'bot',
  isWelcome: true,
  answer:
    'Hi! Select an uploaded PDF above (or search across all your documents) and ask me anything—summaries, explanations in simple language, methodology, findings, or follow-up questions.',
  citations: [],
});

export const AppProvider = ({ children }) => {
  // User-facing retrieval & answer preferences
  const [settings, setSettings] = useState({
    topK: 5,
    alpha: 0.6,
    temperature: 0.2,
  });

  // Indexed documents available in the knowledge base
  const [uploadedDocuments, setUploadedDocuments] = useState([]);

  // Currently selected document filter for AI Chat (null = search all indexed documents)
  const [selectedDocument, setSelectedDocument] = useState(null);

  // Real AI Chat query evaluations recorded during the current session
  const [queryHistory, setQueryHistory] = useState([]);
  const [chatMessages, setChatMessages] = useState([createWelcomeMessage()]);

  const refreshDocuments = useCallback(async () => {
    try {
      const res = await getIndexedDocuments();
      if (Array.isArray(res?.documents)) {
        setUploadedDocuments(
          res.documents.map((doc) => ({
            id: doc.document_id || doc.filename,
            document_id: doc.document_id,
            filename: doc.filename,
            chunks_processed: doc.chunk_count,
            entities_extracted: null,
            upload_date: null,
            status: 'Indexed',
          }))
        );
      }
    } catch {
      // Keep current session list if backend is temporarily unreachable
    }
  }, []);

  useEffect(() => {
    refreshDocuments();
  }, [refreshDocuments]);

  const addDocument = (docInfo) => {
    const newDoc = {
      id: docInfo.document_id || `doc-${Date.now()}`,
      document_id: docInfo.document_id || null,
      filename: docInfo.filename,
      chunks_processed: docInfo.chunks_processed || 0,
      entities_extracted: docInfo.entities_extracted || 0,
      upload_date: new Date().toISOString(),
      status: 'Indexed',
    };
    setUploadedDocuments((prev) => {
      const filtered = prev.filter((d) => d.filename !== newDoc.filename);
      return [newDoc, ...filtered];
    });
    // Automatically focus AI Chat on the newly uploaded document
    setSelectedDocument({
      document_id: newDoc.document_id,
      filename: newDoc.filename,
    });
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
        settings,
        setSettings,
        uploadedDocuments,
        refreshDocuments,
        addDocument,
        selectedDocument,
        setSelectedDocument,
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
