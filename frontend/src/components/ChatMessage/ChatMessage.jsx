import React, { useState } from 'react';
import { User, Bot, Copy, Check, FileText } from 'lucide-react';

function renderInlineFormatting(text) {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
  return parts.map((part, idx) => {
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return (
        <strong key={idx} className="font-semibold text-slate-100">
          {part.slice(2, -2)}
        </strong>
      );
    }
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      return (
        <code key={idx} className="px-1.5 py-0.5 rounded bg-slate-900 text-cyan-300 font-mono text-xs">
          {part.slice(1, -1)}
        </code>
      );
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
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
        <ol key={`list-${blocks.length}`} className="list-decimal pl-5 space-y-1.5 text-slate-200">
          {listItems.map((item, idx) => (
            <li key={idx} className="leading-relaxed">
              {renderInlineFormatting(item)}
            </li>
          ))}
        </ol>
      );
    } else {
      blocks.push(
        <ul key={`list-${blocks.length}`} className="list-disc pl-5 space-y-1.5 text-slate-200">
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
      const codeLines = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith('```')) {
        codeLines.push(lines[i]);
        i += 1;
      }
      blocks.push(
        <pre
          key={`code-${blocks.length}`}
          className="overflow-x-auto rounded-lg bg-slate-950 border border-slate-800 p-3 text-xs text-cyan-100"
        >
          <code>{codeLines.join('\n')}</code>
        </pre>
      );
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
        <div key={`table-${blocks.length}`} className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr>
                {headers.map((header, idx) => (
                  <th key={idx} className="border border-slate-700 bg-slate-900 px-3 py-2 font-semibold">
                    {renderInlineFormatting(header)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, rowIdx) => (
                <tr key={rowIdx}>
                  {headers.map((_, colIdx) => (
                    <td key={colIdx} className="border border-slate-800 px-3 py-2 align-top">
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
        <h4 key={`h4-${blocks.length}`} className="text-sm font-bold text-slate-100 pt-1">
          {renderInlineFormatting(line.slice(4))}
        </h4>
      );
    } else if (line.startsWith('## ') || line.startsWith('# ')) {
      const headingText = line.replace(/^#{1,3}\s+/, '');
      blocks.push(
        <h3 key={`h3-${blocks.length}`} className="text-base font-bold text-slate-100 pt-1">
          {renderInlineFormatting(headingText)}
        </h3>
      );
    } else {
      blocks.push(
        <p key={`p-${blocks.length}`} className="leading-relaxed text-slate-200">
          {renderInlineFormatting(line)}
        </p>
      );
    }
  }

  flushList();
  return <div className="space-y-2.5 text-sm">{blocks}</div>;
}

export const ChatMessage = ({ message }) => {
  const [copied, setCopied] = useState(false);

  const isUser = message.sender === 'user';
  const answerText = message.answer || message.markdown_response || message.text || '';

  const handleCopy = () => {
    navigator.clipboard.writeText(answerText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (isUser) {
    return (
      <div className="flex gap-3 justify-end my-4">
        <div className="max-w-2xl bg-indigo-600/20 border border-indigo-500/30 rounded-2xl rounded-tr-sm px-4 py-3 text-sm text-slate-100 shadow-md">
          <p className="whitespace-pre-wrap leading-relaxed">{message.text}</p>
        </div>
        <div className="w-9 h-9 rounded-xl bg-indigo-600 flex items-center justify-center text-white shrink-0 shadow-md shadow-indigo-600/30">
          <User className="w-5 h-5" />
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

  const uniqueSources = Array.from(
    new Set(
      (message.citations || [])
        .filter((citation) => citation?.source_file && citation.source_file !== 'unknown_document.pdf')
        .map((citation) =>
          citation.page_number
            ? `${citation.source_file}, p. ${citation.page_number}`
            : citation.source_file
        )
    )
  );

  return (
    <div className="flex gap-3.5 my-5">
      <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 via-purple-600 to-cyan-500 p-[1px] shrink-0 shadow-md shadow-indigo-500/20">
        <div className="w-full h-full bg-slate-950 rounded-[11px] flex items-center justify-center text-cyan-400">
          <Bot className="w-5 h-5" />
        </div>
      </div>

      <div className="flex-1 max-w-3xl glass-panel rounded-2xl px-5 py-4 border border-slate-800 space-y-3">
        {message.conflict_resolution?.conflict_detected && (
          <div className="rounded-lg border border-amber-700/60 bg-amber-950/30 px-3 py-2 text-xs text-amber-200">
            Retrieved passages may conflict. Review the cited sources before relying on this answer.
          </div>
        )}
        <FormattedAnswer content={answerText} />

        {!message.isWelcome && (
          <div className="pt-2.5 border-t border-slate-800/70 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
            <div className="flex flex-wrap items-center gap-1.5">
              {!isNotFound &&
                uniqueSources.map((src) => (
                  <span
                    key={src}
                    className="inline-flex items-center gap-1 px-2 py-0.5 rounded-lg bg-slate-900/90 border border-slate-800 text-slate-300"
                  >
                    <FileText className="w-3 h-3 text-cyan-400" />
                    Source: {src}
                  </span>
                ))}
            </div>

            <button
              onClick={handleCopy}
              className="flex items-center gap-1 text-slate-400 hover:text-slate-200 px-2 py-1 rounded-lg hover:bg-slate-800/80 transition-colors ml-auto"
              title="Copy Answer"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              <span>{copied ? 'Copied' : 'Copy'}</span>
            </button>
          </div>
        )}
      </div>
    </div>
  );
};
