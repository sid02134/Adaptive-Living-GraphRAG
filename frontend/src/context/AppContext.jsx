import React, { createContext, useContext, useState } from 'react';

const AppContext = createContext();

export const AppProvider = ({ children }) => {
  // User-facing retrieval & answer preferences
  const [settings, setSettings] = useState({
    topK: 5,
    alpha: 0.6,
    temperature: 0.2,
  });

  // Documents uploaded during the current session
  const [uploadedDocuments, setUploadedDocuments] = useState([]);

  // Real AI Chat query evaluations recorded during the current session
  const [queryHistory, setQueryHistory] = useState([]);

  const addDocument = (docInfo) => {
    const newDoc = {
      id: `doc-${Date.now()}`,
      filename: docInfo.filename,
      chunks_processed: docInfo.chunks_processed || 0,
      entities_extracted: docInfo.entities_extracted || 0,
      upload_date: new Date().toISOString(),
      status: 'Indexed',
    };
    setUploadedDocuments((prev) => [newDoc, ...prev]);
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
        addDocument,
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
