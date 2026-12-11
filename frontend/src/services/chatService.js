import api from './api';

export const askQuestion = async (
  query,
  topK = 5,
  alpha = 0.6,
  documentId = null,
  filename = null,
  chatHistory = [],
  options = {}
) => {
  const payload = {
    query,
    top_k: topK,
    alpha,
  };
  if (documentId) payload.document_id = documentId;
  if (filename) payload.filename = filename;
  if (Array.isArray(options.documentIds) && options.documentIds.length > 0) {
    payload.document_ids = options.documentIds;
  }
  if (Array.isArray(options.filenames) && options.filenames.length > 0) {
    payload.filenames = options.filenames;
  }
  if (options.sessionId) {
    payload.session_id = options.sessionId;
  }
  if (Array.isArray(chatHistory) && chatHistory.length > 0) {
    payload.chat_history = chatHistory;
  }

  return await api.post('/ask', payload);
};

export const listSessions = async () => {
  return await api.get('/sessions');
};

export const getSessionById = async (sessionId) => {
  return await api.get(`/sessions/${encodeURIComponent(sessionId)}`);
};

export const deleteSessionById = async (sessionId) => {
  return await api.delete(`/sessions/${encodeURIComponent(sessionId)}`);
};
