import { useState, useEffect, useRef } from 'react';
import { useParams } from 'react-router-dom';
import chatService from '../../services/chat';
import { Bot, Send, Sparkles } from 'lucide-react';
import './PublicAgent.css';

function generateSessionId() {
  return 'pub_' + Math.random().toString(36).substring(2, 15);
}

export default function PublicAgent() {
  const { slug } = useParams();
  const [agent, setAgent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [streaming, setStreaming] = useState(false);
  const [streamContent, setStreamContent] = useState('');
  const [streamSources, setStreamSources] = useState(null);
  const [sessionId] = useState(generateSessionId());
  const messagesEndRef = useRef(null);

  useEffect(() => {
    loadAgent();
  }, [slug]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, streamContent]);

  const loadAgent = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await chatService.getAgentInfo(slug);
      // Handle both wrapped {success, data} and unwrapped response formats
      const agentData = res?.data ?? res;
      if (!agentData || !agentData.agent_id) {
        throw new Error('Agent data is incomplete');
      }
      setAgent(agentData);
      if (agentData?.branding?.welcome_message) {
        setMessages([{ role: 'assistant', content: agentData.branding.welcome_message }]);
      }
    } catch (err) {
      console.error('Failed to load agent:', slug, err);
      setError(err.message || 'Agent not found');
    } finally {
      setLoading(false);
    }
  };

  const handleSend = async () => {
    const text = input.trim();
    if (!text || streaming) return;
    setInput('');
    setMessages((p) => [...p, { role: 'user', content: text }]);
    setStreaming(true);
    setStreamContent('');
    setStreamSources(null);

    let full = '';
    let capturedSources = null;
    chatService.streamChat(slug, text, sessionId, {
      onToken: (token) => {
        full += token;
        setStreamContent(full);
      },
      onSources: (sources) => {
        capturedSources = sources;
        setStreamSources(sources);
      },
      onDone: () => {
        setMessages((p) => [...p, { role: 'assistant', content: full, sources: capturedSources }]);
        setStreamContent('');
        setStreamSources(null);
        setStreaming(false);
      },
      onError: (err) => {
        setMessages((p) => [...p, { role: 'assistant', content: 'Sorry, an error occurred.' }]);
        setStreamContent('');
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

  // Apply branding CSS variables
  const branding = agent?.branding || {};
  const style = {
    '--agent-primary': branding.primary_color || '#6366f1',
    '--agent-secondary': branding.secondary_color || '#818cf8',
    '--agent-bg': branding.background_color || '#f8fafc',
    '--agent-bubble-user-bg': branding.primary_color || '#6366f1',
    '--agent-bubble-bot-bg': branding.dark_mode ? '#1e293b' : '#ffffff',
    '--agent-text': branding.dark_mode ? '#e2e8f0' : '#1e293b',
    '--agent-font': branding.font_family === 'inter' ? "'Inter', sans-serif" : 'system-ui, sans-serif',
  };

  if (loading) return <div className="public-loading"><div className="spinner" /></div>;
  if (error) return (
    <div className="public-error">
      <h1>Agent Not Found</h1>
      <p>{error}</p>
      <p style={{ fontSize: '13px', color: '#86868b', marginTop: '8px' }}>
        The agent at <strong>/chat/{slug}</strong> could not be loaded.
        It may not exist or may not be active yet.
      </p>
    </div>
  );

  const template = agent?.template || 'minimal';

  return (
    <div className={`public-agent public-agent--template-${template} ${branding.dark_mode ? 'public-agent--dark' : ''}`} style={style}>
      <div className="public-agent__container">
        {/* Header */}
        <header className="public-agent__header">
          {branding.logo_url ? (
            <img src={branding.logo_url} alt={branding.agent_name || 'Agent'} className="public-agent__logo" />
          ) : (
            <div className="public-agent__avatar">
              <Bot size={24} />
            </div>
          )}
          <div>
            <h1 className="public-agent__name">{branding.agent_name || agent?.name || 'AI Assistant'}</h1>
            <p className="public-agent__brand">{branding.brand_name || ''}</p>
          </div>
          <span className="public-agent__powered">
            <Sparkles size={14} />
            Powered by AgentBuilder
          </span>
        </header>

        {/* Messages */}
        <div className="public-agent__messages">
          {messages.map((msg, i) => (
            <div key={i} className={`pub-msg ${msg.role === 'user' ? 'pub-msg--user' : ''}`}>
              {msg.role === 'assistant' && (
                <div className="pub-msg__avatar">
                  {branding.avatar_url ? (
                    <img src={branding.avatar_url} alt="AI" />
                  ) : (
                    <Bot size={18} />
                  )}
                </div>
              )}
              <div className="pub-msg__bubble">
                <div className="pub-msg__content">
                  {msg.content.split('\n').map((line, j) => (
                    <p key={j}>{line || ' '}</p>
                  ))}
                </div>
                {msg.sources && msg.sources.length > 0 && (
                  <div className="pub-msg__sources">
                    <span className="pub-msg__sources-label">Sources:</span>
                    {msg.sources.map((s, j) => (
                      <span key={j} className="pub-msg__source" title={s.content}>
                        {s.filename}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}
          {streamContent && (
            <div className="pub-msg">
              <div className="pub-msg__avatar"><Bot size={18} /></div>
              <div className="pub-msg__bubble">
                <div className="pub-msg__content">
                  {streamContent.split('\n').map((line, j) => <p key={j}>{line || ' '}</p>)}
                </div>
                <span className="pub-msg__cursor">|</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <div className="public-agent__input">
          <input
            type="text"
            className="form-input pub-input"
            placeholder={branding.placeholder_text || 'Type your message...'}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={streaming}
          />
          <button
            className="btn btn-primary pub-send"
            onClick={handleSend}
            disabled={!input.trim() || streaming}
          >
            <Send size={18} />
          </button>
        </div>
      </div>
    </div>
  );
}
