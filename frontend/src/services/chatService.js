import api from './api';

export const askQuestion = async (
  query,
  topK = 5,
  alpha = 0.6,
  documentId = null,
  filename = null,
  chatHistory = []
) => {
  const payload = {
    query,
    top_k: topK,
    alpha: alpha,
  };
  if (documentId) payload.document_id = documentId;
  if (filename) payload.filename = filename;
  if (Array.isArray(chatHistory) && chatHistory.length > 0) {
    payload.chat_history = chatHistory;
  }

  return await api.post('/ask', payload);
};
