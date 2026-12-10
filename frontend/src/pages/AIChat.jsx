import React, { useState, useRef, useEffect } from 'react';
import { MessageSquare, Trash2, Sparkles, FileText } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { askQuestion } from '../services/chatService';
import { ChatMessage } from '../components/ChatMessage/ChatMessage';
import { ChatInput } from '../components/ChatInput/ChatInput';
import { ErrorCard } from '../components/ErrorState/ErrorCard';

export const AIChat = () => {
  const {
    recordQueryResult,
    uploadedDocuments,
    selectedDocument,
    setSelectedDocument,
    chatMessages,
    setChatMessages,
  } = useApp();

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [chatMessages, loading]);

  const handleSendMessage = async (queryText, topK, alpha) => {
    const activeDocumentId = selectedDocument?.document_id || null;
    const activeFilename = selectedDocument?.filename || null;
    const activeDocumentKey = activeDocumentId || activeFilename;
    const userMsg = {
      id: `user-${Date.now()}`,
      sender: 'user',
      text: queryText,
      document_id: activeDocumentId,
      filename: activeFilename,
    };

    const recentHistory = chatMessages
      .filter((m) => !m.isWelcome && (m.document_id || m.filename || null) === activeDocumentKey)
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
        selectedDocument?.document_id || null,
        selectedDocument?.filename || null,
        recentHistory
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
        document_id: activeDocumentId,
        filename: activeFilename,
      };

      setChatMessages((prev) => [...prev, botMsg]);
      // Keep Trust Evaluation & Knowledge Insights updated internally without cluttering chat
      recordQueryResult(botMsg);
    } catch (err) {
      setError(err.message || 'Unable to generate an answer right now. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleClearChat = () => {
    setChatMessages([
      {
        id: 'welcome-msg',
        sender: 'bot',
        isWelcome: true,
        answer: 'Conversation cleared. What would you like to know about your document?',
        citations: [],
      },
    ]);
    setError(null);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-7rem)] max-w-4xl mx-auto">
      {/* Top Workspace Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pb-4 border-b border-slate-800 shrink-0">
        <div>
          <h2 className="text-xl font-extrabold text-slate-100 tracking-tight flex items-center gap-2">
            <MessageSquare className="w-5 h-5 text-cyan-400" />
            AI Document Assistant
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            {selectedDocument?.filename
              ? `Focused on: ${selectedDocument.filename}`
              : 'Ask questions across your uploaded documents with conversational follow-ups'}
          </p>
        </div>

        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1.5 bg-slate-900 border border-slate-800 rounded-xl px-2.5 py-1.5 text-xs">
            <FileText className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
            <select
              value={selectedDocument?.filename || ''}
              onChange={(e) => {
                const fname = e.target.value;
                if (!fname) {
                  setSelectedDocument(null);
                } else {
                  const match = uploadedDocuments.find((d) => d.filename === fname);
                  setSelectedDocument({
                    document_id: match?.document_id || null,
                    filename: fname,
                  });
                }
              }}
              aria-label="Filter by Document"
              className="bg-transparent text-slate-200 focus:outline-none max-w-[210px] truncate cursor-pointer"
            >
              <option value="" className="bg-slate-950 text-slate-200">
                All Indexed Documents
              </option>
              {uploadedDocuments.map((doc) => (
                <option key={doc.filename} value={doc.filename} className="bg-slate-950 text-slate-200">
                  {doc.filename}
                </option>
              ))}
            </select>
          </div>

          <button
            onClick={handleClearChat}
            className="p-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700 text-xs flex items-center gap-1.5 transition-colors"
            title="New Chat"
          >
            <Trash2 className="w-4 h-4 text-rose-400" />
            <span className="hidden sm:inline">New Chat</span>
          </button>
        </div>
      </div>

      {/* Messages Thread Container */}
      <div className="flex-1 overflow-y-auto py-4 px-1 space-y-2">
        {chatMessages.map((msg) => (
          <ChatMessage key={msg.id} message={msg} />
        ))}

        {loading && (
          <div className="flex gap-3.5 my-5">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 via-purple-600 to-cyan-500 p-[1px] shrink-0">
              <div className="w-full h-full bg-slate-950 rounded-[11px] flex items-center justify-center text-cyan-400">
                <Sparkles className="w-4 h-4 animate-pulse" />
              </div>
            </div>
            <div className="glass-panel rounded-2xl px-4 py-3 border border-slate-800 text-xs text-slate-300 flex items-center gap-2.5">
              <span className="inline-flex gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-bounce" />
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-bounce [animation-delay:150ms]" />
                <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-bounce [animation-delay:300ms]" />
              </span>
              <span>Reading your document and crafting a response...</span>
            </div>
          </div>
        )}

        {error && <ErrorCard title="Unable to Process Question" message={error} />}

        <div ref={messagesEndRef} />
      </div>

      {/* Sticky Bottom Input Bar */}
      <div className="pt-2 border-t border-slate-800/80 shrink-0">
        <ChatInput onSendMessage={handleSendMessage} loading={loading} />
      </div>
    </div>
  );
};
