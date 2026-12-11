import React, { useState } from 'react';
import { FileText, Search, Upload } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { PDFUploader } from '../components/DocumentCard/PDFUploader';
import { DocumentCard } from '../components/DocumentCard/DocumentCard';
import { EmptyState } from '../components/EmptyState/EmptyState';

export const Documents = () => {
  const { uploadedDocuments, documentsLoading, documentsError, refreshDocuments } = useApp();
  const [searchQuery, setSearchQuery] = useState('');

  const filteredDocs = uploadedDocuments.filter((doc) =>
    doc.filename.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="space-y-8">
      {/* Header */}
      <div>
        <h2 className="text-2xl font-extrabold text-[var(--text-primary)] tracking-tight flex items-center gap-2">
          <FileText className="w-6 h-6 text-[var(--accent-primary)]" />
          Document Management
        </h2>
        <p className="text-xs text-[var(--text-secondary)] mt-1">
          Upload PDF documents to extract page-tracked text chunks, identify entities, and index them for AI Q&amp;A.
        </p>
      </div>

      {/* PDF Upload Section */}
      <div className="glass-panel p-6 rounded-3xl space-y-4">
        <h3 className="font-bold text-sm text-[var(--text-primary)] flex items-center gap-2">
          <Upload className="w-4 h-4 text-[var(--accent-primary)]" />
          Upload Research PDF Document
        </h3>
        <PDFUploader />
      </div>

      {/* Document Library List */}
      <div className="glass-panel p-6 rounded-3xl space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-[var(--border-color)]">
          <div>
            <h3 className="font-bold text-sm text-[var(--text-primary)]">Indexed Document Library</h3>
            <p className="text-xs text-[var(--text-secondary)] mt-0.5">
              Showing {filteredDocs.length} of {uploadedDocuments.length} indexed documents
            </p>
          </div>

          <div className="relative">
            <Search className="w-4 h-4 text-[var(--text-secondary)] absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search documents by name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="app-input rounded-xl pl-9 pr-4 py-2 text-xs w-full sm:w-64"
            />
          </div>
        </div>

        {documentsLoading && (
          <p role="status" className="text-xs text-[var(--text-secondary)]">
            Loading indexed documents...
          </p>
        )}

        {documentsError && (
          <div role="alert" className="flex items-center justify-between gap-3 text-xs text-[var(--text-secondary)]">
            <span>{documentsError}</span>
            <button type="button" className="btn-secondary px-3 py-1.5 rounded-lg" onClick={refreshDocuments}>
              Retry
            </button>
          </div>
        )}

        {!documentsLoading && !documentsError && filteredDocs.length === 0 ? (
          <EmptyState
            title="No indexed documents found"
            message="Upload a PDF above to process its text, extract entities, and make it available for AI Chat."
            icon={FileText}
          />
        ) : filteredDocs.length > 0 && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredDocs.map((doc) => (
              <DocumentCard key={doc.id} doc={doc} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
