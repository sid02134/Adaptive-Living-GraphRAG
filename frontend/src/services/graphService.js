import api from './api';

export const getKnowledgeGraph = async (
  queryEntity = '',
  entityType = '',
  sourceDocument = '',
  limit = 120
) => {
  const params = {};
  if (queryEntity) params.query_entity = queryEntity;
  if (entityType) params.entity_type = entityType;
  if (sourceDocument) params.source_document = sourceDocument;
  if (limit) params.limit = limit;
  return await api.get('/graph', { params });
};

export const syncGraphFromDocuments = async (filename = '') => {
  const params = {};
  if (filename) params.filename = filename;
  return await api.post('/graph/sync-documents', null, { params });
};
