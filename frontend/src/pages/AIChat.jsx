import React, { useState, useRef, useEffect } from 'react';
import { MessageSquare, Trash2, Sparkles, Cpu } from 'lucide-react';
import { useApp } from '../context/AppContext';
import { askQuestion } from '../services/chatService';
import { ChatMessage } from '../components/ChatMessage/ChatMessage';
import { ChatInput } from '../components/ChatInput/ChatInput';
import { ErrorCard } from '../components/ErrorState/ErrorCard';

export const AIChat = () => {
  const { recordQueryResult } = useApp();
  const [messages, setMessages] = useState([
    {
      id: 'welcome-msg',
      sender: 'bot',
      isWelcome: true,
      answer:
        'Hello! I am your Adaptive Living GraphRAG Assistant. Ask any question about your uploaded documents—I will retrieve relevant passages, verify concept relationships, evaluate confidence, and provide a cited answer.',
      markdown_response:
        'Hello! I am your **Adaptive Living GraphRAG Assistant**.\n\nAsk any question about your uploaded documents—I will retrieve relevant passages, verify concept relationships, evaluate confidence, and provide a cited answer.',
      citations: [],
      sources: [],
    },
  ]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, loading]);

  const handleSendMessage = async (queryText, topK, alpha) => {
    const userMsg = {
      id: `user-${Date.now()}`,
      sender: 'user',
      text: queryText,
    };

    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);
    setError(null);

    try {
      const response = await askQuestion(queryText, topK, alpha);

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
        processing_time_ms: response.processing_time_ms,
      };

      setMessages((prev) => [...prev, botMsg]);
      recordQueryResult(botMsg);
    } catch (err) {
      setError(err.message || 'Unable to generate an answer right now. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleClearChat = () => {
    setMessages([
      {
        id: 'welcome-msg',
        sender: 'bot',
        isWelcome: true,
        answer: 'Chat cleared. Ask a new question to retrieve grounded answers and citations.',
        markdown_response: 'Chat cleared. Ask a new question to retrieve grounded answers and citations.',
        citations: [],
        sources: [],
      },
    ]);
    setError(null);
  };

  return (
    <div className="flex flex-col h-[calc(100vh-7rem)] max-w-5xl mx-auto">
      {/* Top Workspace Header */}
      <div className="flex items-center justify-between pb-4 border-b border-slate-800 shrink-0">
        <div>
          <h2 className="text-xl font-extrabold text-slate-100 tracking-tight flex items-center gap-2">
            <MessageSquare className="w-5 h-5 text-cyan-400" />
            AI Research Assistant
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Ask questions across your documents with hybrid retrieval, citations, and trust scoring
          </p>
        </div>

        <button
          onClick={handleClearChat}
          className="p-2 rounded-xl bg-slate-900 border border-slate-800 text-slate-400 hover:text-slate-200 hover:border-slate-700 text-xs flex items-center gap-1.5 transition-colors"
          title="Clear Conversation History"
        >
          <Trash2 className="w-4 h-4 text-rose-400" />
          <span className="hidden sm:inline">Clear Chat</span>
        </button>
      </div>

      {/* Messages Thread Container */}
      <div className="flex-1 overflow-y-auto py-4 px-1 space-y-4">
        {messages.map((msg) => (
          <ChatMessage key={msg.id} message={msg} />
        ))}

        {loading && (
          <div className="flex gap-3 my-6 animate-pulse">
            <div className="w-9 h-9 rounded-xl bg-slate-900 border border-slate-800 flex items-center justify-center text-cyan-400">
              <Cpu className="w-5 h-5 animate-spin" />
            </div>
            <div className="flex-1 glass-panel rounded-2xl p-4 border border-slate-800 text-xs text-cyan-300 font-mono flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-cyan-400 animate-spin" />
              <span>Searching evidence, verifying graph context, and generating cited answer...</span>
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
