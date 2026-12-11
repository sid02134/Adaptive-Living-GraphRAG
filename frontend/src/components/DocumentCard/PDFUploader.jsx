import React, { useState, useRef } from 'react';
import { Upload, CheckCircle2, AlertCircle, Loader2 } from 'lucide-react';
import { uploadDocument } from '../../services/documentService';
import { useApp } from '../../context/AppContext';

export const PDFUploader = ({ onUploadSuccess }) => {
  const { addDocument, refreshDocuments } = useApp();
  const [isDragging, setIsDragging] = useState(false);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [statusMessage, setStatusMessage] = useState(null);
  const [errorMessage, setErrorMessage] = useState(null);
  const fileInputRef = useRef(null);

  const handleFileSelect = async (file) => {
    if (!file) return;

    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setErrorMessage('Invalid file format. Only PDF files are supported.');
      return;
    }

    setLoading(true);
    setProgress(0);
    setStatusMessage('Uploading PDF and building knowledge graph...');
    setErrorMessage(null);

    try {
      const response = await uploadDocument(file, (percent) => {
        setProgress(percent);
      });

      setStatusMessage(
        `Successfully ingested '${response.filename}'. Created ${response.chunks_processed} chunks & extracted ${response.entities_extracted} graph entities.`
      );

      addDocument(response);
      await refreshDocuments();

      if (onUploadSuccess) {
        onUploadSuccess(response);
      }
    } catch (err) {
      setErrorMessage(err.message || 'PDF ingestion failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0]);
    }
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setIsDragging(false);
  };

  return (
    <div className="space-y-4">
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onClick={() => !loading && fileInputRef.current?.click()}
        className={`relative border-2 border-dashed rounded-2xl p-8 text-center cursor-pointer transition-all duration-200 ${
          isDragging
            ? 'border-[var(--accent-primary)] bg-[var(--accent-soft)]'
            : 'border-[var(--border-strong)] hover:border-[var(--accent-primary)] bg-[var(--bg-secondary)] hover:bg-[var(--bg-hover)]'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf"
          className="hidden"
          onChange={(e) => e.target.files?.[0] && handleFileSelect(e.target.files[0])}
        />

        <div className="flex flex-col items-center justify-center space-y-3">
          <div className="p-4 rounded-2xl bg-[var(--accent-soft)] border border-[var(--accent-border)] text-[var(--accent-primary)]">
            {loading ? <Loader2 className="w-8 h-8 animate-spin" /> : <Upload className="w-8 h-8" />}
          </div>

          <div>
            <h3 className="font-bold text-base text-[var(--text-primary)]">
              {loading ? 'Processing Document...' : 'Drag & drop PDF document here'}
            </h3>
            <p className="text-xs text-[var(--text-secondary)] mt-1">
              Extracts page-aware text chunks, named entities, and semantic relationships automatically
            </p>
          </div>

          {!loading && (
            <button type="button" className="px-4 py-2 rounded-xl btn-primary font-semibold text-xs shadow-xs">
              Browse PDF File
            </button>
          )}

          {loading && (
            <div className="w-full max-w-xs mt-2">
              <div className="flex justify-between text-xs text-[var(--text-secondary)] mb-1">
                <span>Ingestion Pipeline</span>
                <span>{progress}%</span>
              </div>
              <div className="w-full bg-[var(--bg-sidebar)] rounded-full h-2 overflow-hidden border border-[var(--border-color)]">
                <div
                  className="bg-[var(--accent-primary)] h-full transition-all duration-300"
                  style={{ width: `${progress}%` }}
                />
              </div>
            </div>
          )}
        </div>
      </div>

      {statusMessage && (
        <div
          className="p-4 rounded-xl border text-xs flex items-start gap-2.5"
          style={{
            backgroundColor: 'var(--badge-success-bg)',
            borderColor: 'var(--badge-success-border)',
            color: 'var(--badge-success-text)',
          }}
        >
          <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
          <p className="font-semibold">{statusMessage}</p>
        </div>
      )}

      {errorMessage && (
        <div
          className="p-4 rounded-xl border text-xs flex items-start gap-2.5"
          style={{
            backgroundColor: 'var(--badge-danger-bg)',
            borderColor: 'var(--badge-danger-border)',
            color: 'var(--badge-danger-text)',
          }}
        >
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <p className="font-semibold">{errorMessage}</p>
        </div>
      )}
    </div>
  );
};
