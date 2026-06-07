import { useState, useRef, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import orchestratorService from '../../services/orchestrator';
import { Bot, Send, Sparkles, Plus, Paperclip, FileText, Database, X } from 'lucide-react';
import './Orchestrator.css';

function generateSessionId() {
  return 'session_' + Math.random().toString(36).substring(2, 15);
}

/** Map file extension to a human-friendly label + icon */
function getFileInfo(filename) {
  const ext = filename.split('.').pop()?.toLowerCase();
  const dbExts = ['db', 'sqlite', 'sqlite3'];
  const docExts = ['pdf', 'docx', 'txt', 'csv'];

  if (dbExts.includes(ext)) {
    return { label: 'Database', icon: Database, color: '#34c759' };
  }
  if (docExts.includes(ext)) {
    if (ext === 'pdf') return { label: 'PDF Document', icon: FileText, color: '#ff3b30' };
    if (ext === 'docx') return { label: 'Word Document', icon: FileText, color: '#007aff' };
    if (ext === 'csv') return { label: 'CSV File', icon: FileText, color: '#34c759' };
    return { label: 'Text File', icon: FileText, color: '#5856d6' };
  }
  return { label: 'File', icon: Paperclip, color: '#86868b' };
}

export default function Orchestrator() {
  const { sessionId } = useParams();
  const [sessionIdState] = useState(sessionId || generateSessionId());
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: "Hi! I'm your AI agent builder. Tell me what kind of agent you'd like to create, and I'll guide you through the process.\n\nFor example:\n- \"I need a chatbot for my HR documents\"\n- \"I want to query my sales database using natural language\"\n- \"Build me a customer support assistant\"",
    },
  ]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [streamingContent, setStreamingContent] = useState('');
  const [attachedFile, setAttachedFile] = useState(null);
  const fileInputRef = useRef(null);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamingContent]);

  const handleFileSelect = (e) => {
    const file = e.target.files?.[0];
    if (file) {
      setAttachedFile(file);
    }
    // Reset the input so the same file can be re-selected
    e.target.value = '';
  };

  const removeAttachment = () => {
    setAttachedFile(null);
  };

  const handleSend = async () => {
    const text = input.trim();
    if ((!text && !attachedFile) || streaming) return;

    // Build user message content
    let userContent = text || '';
    let attachmentInfo = null;

    if (attachedFile) {
      const { label } = getFileInfo(attachedFile.name);
      attachmentInfo = { name: attachedFile.name, size: attachedFile.size, label };
      if (!userContent) {
        userContent = `Uploading: ${attachedFile.name}`;
      }
    }

    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: userContent, attachment: attachmentInfo }]);
    setAttachedFile(null);
    setStreaming(true);
    setStreamingContent('');

    let fullResponse = '';

    orchestratorService.streamChat(userContent, sessionIdState, {
      onToken: (token) => {
        fullResponse += token;
        setStreamingContent(fullResponse);
      },
      onDone: () => {
        setMessages((prev) => [...prev, { role: 'assistant', content: fullResponse }]);
        setStreamingContent('');
        setStreaming(false);
      },
      onError: (err) => {
        setMessages((prev) => [...prev, { role: 'assistant', content: `Sorry, something went wrong: ${err.message}` }]);
        setStreamingContent('');
        setStreaming(false);
      },
    });
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="orchestrator">
      <div className="orchestrator__header">
        <div>
          <h1 className="orchestrator__title">
            <Sparkles size={22} />
            Agent Builder
          </h1>
          <p className="orchestrator__subtitle">Chat with the AI to create your agent. Attach PDFs for RAG or .db files for NL2SQL.</p>
        </div>
        <button className="btn btn-secondary" onClick={() => window.location.reload()}>
          <Plus size={16} /> New Conversation
        </button>
      </div>

      <div className="orchestrator__chat">
        <div className="orchestrator__messages">
          {messages.map((msg, i) => (
            <div key={i} className={`orch-msg ${msg.role === 'user' ? 'orch-msg--user' : ''}`}>
              {msg.role === 'assistant' && (
                <div className="orch-msg__avatar">
                  <Bot size={18} />
                </div>
              )}
              <div>
                <div className="orch-msg__bubble">
                  {msg.content.split('\n').map((line, j) => (
                    <p key={j}>{line || ' '}</p>
                  ))}
                </div>
                {/* Show attachment chip on user messages */}
                {msg.attachment && (
                  <div className="orch-msg__attachment">
                    {(() => {
                      const { icon: AttIcon, color } = getFileInfo(msg.attachment.name);
                      return (
                        <>
                          <AttIcon size={14} style={{ color }} />
                          <span className="orch-msg__attachment-name">{msg.attachment.name}</span>
                          <span className="orch-msg__attachment-size">
                            {(msg.attachment.size / 1024).toFixed(1)} KB
                          </span>
                        </>
                      );
                    })()}
                  </div>
                )}
              </div>
            </div>
          ))}
          {streamingContent && (
            <div className="orch-msg">
              <div className="orch-msg__avatar">
                <Bot size={18} />
              </div>
              <div className="orch-msg__bubble">
                {streamingContent.split('\n').map((line, j) => (
                  <p key={j}>{line || ' '}</p>
                ))}
                <span className="orch-msg__cursor">|</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Attachment preview chip */}
        {attachedFile && (
          <div className="orchestrator__attachment-preview">
            {(() => {
              const { label, icon: AttIcon, color } = getFileInfo(attachedFile.name);
              return (
                <div className="orch-attachment-chip">
                  <AttIcon size={16} style={{ color }} />
                  <div className="orch-attachment-chip__info">
                    <span className="orch-attachment-chip__name">{attachedFile.name}</span>
                    <span className="orch-attachment-chip__meta">
                      {label} · {(attachedFile.size / 1024).toFixed(1)} KB
                    </span>
                  </div>
                  <button className="orch-attachment-chip__remove" onClick={removeAttachment} title="Remove attachment">
                    <X size={14} />
                  </button>
                </div>
              );
            })()}
          </div>
        )}

        <div className="orchestrator__input">
          {/* Hidden file input */}
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.txt,.csv,.db,.sqlite,.sqlite3"
            onChange={handleFileSelect}
            style={{ display: 'none' }}
            id="orch-file-input"
          />

          {/* Attach button */}
          <button
            className="btn-icon orch-attach-btn"
            onClick={() => fileInputRef.current?.click()}
            title="Attach a PDF (RAG) or database file (NL2SQL)"
            disabled={streaming}
          >
            <Paperclip size={18} />
          </button>

          <textarea
            ref={inputRef}
            className="form-input orch-input"
            placeholder={attachedFile ? 'Add a message about your file (optional)...' : 'Describe the agent you want to build...'}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            rows={2}
            disabled={streaming}
          />
          <button
            className="btn btn-primary orch-send"
            onClick={handleSend}
            disabled={(!input.trim() && !attachedFile) || streaming}
          >
            <Send size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}
