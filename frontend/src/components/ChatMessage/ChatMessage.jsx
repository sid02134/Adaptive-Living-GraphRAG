import React, { useState } from 'react';
import { User, Bot, Copy, Check, FileText, AlertTriangle } from 'lucide-react';

function renderInlineFormatting(text) {
  const parts = String(text || '').split(/(\*\*[^*]+\*\*|`[^`]+`|\[Source:[^\]]+\])/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-[var(--text-primary)]">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      return (
        <code
          key={idx}
          className="px-1.5 py-0.5 rounded bg-[var(--bg-sidebar)] text-[var(--accent-primary)] border border-[var(--border-color)] font-mono text-xs"
        >
          {part.slice(1, -1)}
        </code>
      );
    }
    if (part.startsWith('[Source:') && part.endsWith(']')) {
      return (
        <span
          key={idx}
          className="inline-flex items-center px-1.5 py-0.5 mx-0.5 rounded-md bg-[var(--accent-soft)] text-[var(--accent-primary)] border border-[var(--accent-border)] text-[11px] font-medium align-baseline"
        >
          {part.slice(1, -1)}
        </span>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

function highlightCodeLine(line) {
  const trimmed = line.trim();
  if (trimmed.startsWith('#') || trimmed.startsWith('//')) {
    return <span className="text-emerald-600 dark:text-emerald-400 italic">{line}</span>;
  }
  const tokens = line.split(/(\b(?:def|class|return|import|from|const|let|var|function|async|await|if|else|elif|for|while|in|try|except|MATCH|WHERE|RETURN|MERGE|CREATE|SELECT|FROM)\b|"[^"]*"|'[^']*'|\b\d+(?:\.\d+)?\b)/g);
  return tokens.map((tok, i) => {
    if (/^(def|class|return|import|from|const|let|var|function|async|await|if|else|elif|for|while|in|try|except|MATCH|WHERE|RETURN|MERGE|CREATE|SELECT|FROM)$/.test(tok)) {
      return (
        <span key={i} className="text-blue-600 dark:text-blue-400 font-semibold">
          {tok}
        </span>
      );
    }
    if ((tok.startsWith('"') && tok.endsWith('"')) || (tok.startsWith("'") && tok.endsWith("'"))) {
      return (
        <span key={i} className="text-amber-700 dark:text-amber-300">
          {tok}
        </span>
      );
    }
    if (/^\d+(?:\.\d+)?$/.test(tok)) {
      return (
        <span key={i} className="text-purple-600 dark:text-purple-400">
          {tok}
        </span>
      );
    }
    return <React.Fragment key={i}>{tok}</React.Fragment>;
  });
}

function CodeBlock({ language, code }) {
  const [copiedCode, setCopiedCode] = useState(false);

  const handleCopyCode = () => {
    navigator.clipboard?.writeText(code);
    setCopiedCode(true);
    setTimeout(() => setCopiedCode(false), 1800);
  };

  return (
    <div className="rounded-xl overflow-hidden border border-[var(--border-color)] bg-[var(--bg-code)]">
      <div className="flex items-center justify-between px-3 py-1.5 bg-[var(--bg-sidebar)] border-b border-[var(--border-color)] text-[11px] text-[var(--text-secondary)]">
        <span className="font-mono uppercase tracking-wide">{language || 'code'}</span>
        <button
          type="button"
          onClick={handleCopyCode}
          className="inline-flex items-center gap-1 hover:text-[var(--text-primary)] transition-colors"
        >
          {copiedCode ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
          <span>{copiedCode ? 'Copied' : 'Copy'}</span>
        </button>
      </div>
      <pre className="overflow-x-auto p-3 text-xs leading-relaxed font-mono text-[var(--text-primary)]">
        <code>
          {code.split('\n').map((line, idx) => (
            <div key={idx}>{highlightCodeLine(line)}</div>
          ))}
        </code>
      </pre>
    </div>
  );
}

function FormattedAnswer({ content }) {
  const lines = String(content || '').split('\n');
  const blocks = [];
  let listItems = [];
  let listType = null;

  const parseTableCells = (line) =>
    line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map((cell) => cell.trim());
  const isTableDivider = (line) =>
    /^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?$/.test(line.trim());

  const flushList = () => {
    if (listItems.length === 0) return;
    if (listType === 'ol') {
      blocks.push(
        <ol key={`list-${blocks.length}`} className="list-decimal pl-5 space-y-1.5 text-[var(--text-primary)]">
          {listItems.map((item, idx) => (
            <li key={idx} className="leading-relaxed">
              {renderInlineFormatting(item)}
            </li>
          ))}
        </ol>
      );
    } else {
      blocks.push(
        <ul key={`list-${blocks.length}`} className="list-disc pl-5 space-y-1.5 text-[var(--text-primary)]">
          {listItems.map((item, idx) => (
            <li key={idx} className="leading-relaxed">
              {renderInlineFormatting(item)}
            </li>
          ))}
        </ul>
      );
    }
    listItems = [];
    listType = null;
  };

  for (let i = 0; i < lines.length; i += 1) {
    const rawLine = lines[i];
    const line = rawLine.trim();

    if (line.startsWith('```')) {
      flushList();
      const language = line.slice(3).trim();
      const codeLines = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i += 1;
      }
      blocks.push(<CodeBlock key={`code-${blocks.length}`} language={language} code={codeLines.join('\n')} />);
      continue;
    }

    if (i + 1 < lines.length && isTableDivider(lines[i + 1])) {
      flushList();
      const headers = parseTableCells(rawLine);
      const rows = [];
      i += 2;
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        rows.push(parseTableCells(lines[i]));
        i += 1;
      }
      i -= 1;
      blocks.push(
        <div key={`table-${blocks.length}`} className="overflow-x-auto rounded-xl border border-[var(--border-color)]">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="bg-[var(--bg-secondary)]">
                {headers.map((header, idx) => (
                  <th
                    key={idx}
                    className="border-b border-[var(--border-color)] px-3.5 py-2.5 text-xs font-semibold text-[var(--text-primary)]"
                  >
                    {renderInlineFormatting(header)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, rowIdx) => (
                <tr key={rowIdx} className="border-b last:border-b-0 border-[var(--border-color)] hover:bg-[var(--bg-hover)]/60">
                  {headers.map((_, colIdx) => (
                    <td key={colIdx} className="px-3.5 py-2.5 align-top text-xs text-[var(--text-primary)]">
                      {renderInlineFormatting(row[colIdx] || '')}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
      continue;
    }

    if (!line) {
      flushList();
      continue;
    }

    const bulletMatch = line.match(/^[-*•]\s+(.*)$/);
    const numMatch = line.match(/^\d+[.)]\s+(.*)$/);

    if (bulletMatch) {
      if (listType === 'ol') flushList();
      listType = 'ul';
      listItems.push(bulletMatch[1]);
      continue;
    }

    if (numMatch) {
      if (listType === 'ul') flushList();
      listType = 'ol';
      listItems.push(numMatch[1]);
      continue;
    }

    flushList();

    if (line.startsWith('### ')) {
      blocks.push(
        <h4 key={`h4-${blocks.length}`} className="text-sm font-bold text-[var(--text-primary)] pt-1">
          {renderInlineFormatting(line.slice(4))}
        </h4>
      );
    } else if (line.startsWith('## ') || line.startsWith('# ')) {
      const headingText = line.replace(/^#{1,3}\s+/, '');
      blocks.push(
        <h3 key={`h3-${blocks.length}`} className="text-base font-bold text-[var(--text-primary)] pt-1">
          {renderInlineFormatting(headingText)}
        </h3>
      );
    } else {
      blocks.push(
        <p key={`p-${blocks.length}`} className="leading-relaxed text-[var(--text-primary)]">
          {renderInlineFormatting(line)}
        </p>
      );
    }
  }

  flushList();
  return <div className="space-y-2.5 text-sm">{blocks}</div>;
}

export const ChatMessage = ({ message, onCitationClick }) => {
  const [copied, setCopied] = useState(false);

  const isUser = message.sender === 'user';
  const answerText = message.answer || message.markdown_response || message.text || '';

  const handleCopy = () => {
    navigator.clipboard?.writeText(answerText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (isUser) {
    return (
      <div className="flex gap-3 justify-end my-4">
        <div className="max-w-2xl bg-[var(--accent-primary)] text-white rounded-2xl rounded-tr-sm px-4 py-3 text-sm shadow-xs">
          <p className="whitespace-pre-wrap leading-relaxed">{message.text}</p>
        </div>
        <div className="w-8 h-8 rounded-full bg-[var(--bg-sidebar)] border border-[var(--border-color)] flex items-center justify-center text-[var(--text-primary)] shrink-0">
          <User className="w-4 h-4" />
        </div>
      </div>
    );
  }

  const lowerAnswer = answerText.toLowerCase();
  const isNotFound =
    lowerAnswer.includes("couldn't find this information") ||
    lowerAnswer.includes('could not find') ||
    lowerAnswer.includes('does not contain information') ||
    lowerAnswer.includes('do not contain sufficient information');

  const citationMap = new Map();
  (message.citations || []).forEach((citation) => {
    if (!citation?.source_file || citation.source_file === 'unknown_document.pdf') return;
    const label = citation.page_number
      ? `${citation.source_file}, Page ${citation.page_number}`
      : citation.source_file;
    if (!citationMap.has(label)) {
      citationMap.set(label, { label, citation });
    }
  });
  const uniqueSources = Array.from(citationMap.values());

  return (
    <div className="flex gap-3.5 my-5">
      <div className="w-8 h-8 rounded-full bg-[var(--accent-soft)] border border-[var(--accent-border)] flex items-center justify-center text-[var(--accent-primary)] shrink-0">
        <Bot className="w-4 h-4" />
      </div>

      <div className="flex-1 max-w-3xl glass-panel rounded-2xl px-5 py-4 space-y-3">
        {message.conflict_resolution?.conflict_detected && (
          <div
            className="rounded-xl border px-3 py-2 text-xs flex items-center gap-2"
            style={{
              backgroundColor: 'var(--badge-warn-bg)',
              borderColor: 'var(--badge-warn-border)',
              color: 'var(--badge-warn-text)',
            }}
          >
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>Retrieved passages may conflict. Review the cited sources before relying on this answer.</span>
          </div>
        )}

        <FormattedAnswer content={answerText} />

        {!message.isWelcome && (
          <div className="pt-2.5 border-t border-[var(--border-color)] flex flex-wrap items-center justify-between gap-2 text-[11px] text-[var(--text-secondary)]">
            <div className="flex flex-wrap items-center gap-1.5">
              {!isNotFound &&
                uniqueSources.map(({ label, citation }) => (
                  <button
                    key={label}
                    type="button"
                    onClick={() => onCitationClick && onCitationClick(citation)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[var(--bg-secondary)] hover:bg-[var(--accent-soft)] border border-[var(--border-color)] hover:border-[var(--accent-border)] text-[var(--text-primary)] font-medium transition-colors"
                    title="Inspect source citation"
                  >
                    <FileText className="w-3 h-3 text-[var(--accent-primary)]" />
                    <span>[{label}]</span>
                  </button>
                ))}
            </div>

            <button
              type="button"
              onClick={handleCopy}
              className="flex items-center gap-1 text-[var(--text-secondary)] hover:text-[var(--text-primary)] px-2 py-1 rounded-lg hover:bg-[var(--bg-hover)] transition-colors ml-auto"
              title="Copy Answer"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
