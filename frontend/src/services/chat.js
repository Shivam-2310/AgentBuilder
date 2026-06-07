const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1';
const PUBLIC_API = `${API_BASE}/public`;

/**
 * Public chat service for deployed agents (no auth required).
 */
const chatService = {
  async getAgentInfo(slug) {
    let response;
    try {
      response = await fetch(`${PUBLIC_API}/agents/${slug}`);
    } catch (networkErr) {
      throw new Error('Unable to connect to the server. Please try again later.');
    }

    if (!response.ok) {
      if (response.status === 404) {
        throw new Error('This agent does not exist or is not active yet.');
      }
      const errBody = await response.json().catch(() => ({}));
      throw new Error(errBody.detail || `Server error (${response.status})`);
    }

    const json = await response.json().catch(() => null);
    if (!json) {
      throw new Error('Received empty response from server.');
    }
    return json;
  },

  streamChat(slug, message, sessionId, { onToken, onSources, onDone, onError }) {
    const controller = new AbortController();

    fetch(`${PUBLIC_API}/agents/${slug}/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, session_id: sessionId }),
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) {
          const err = await response.json().catch(() => ({}));
          onError?.(new Error(err.detail || `Server error (${response.status})`));
          return;
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';
        let finished = false;  // guard against double onDone

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          let currentEvent = 'token';

          for (const line of lines) {
            if (line.startsWith('event: ')) {
              currentEvent = line.slice(7).trim();
            } else if (line.startsWith('data: ')) {
              try {
                const payload = JSON.parse(line.slice(6));
                if (currentEvent === 'token' && payload.text) {
                  onToken?.(payload.text);
                } else if (currentEvent === 'sources') {
                  onSources?.(payload.sources);
                } else if (currentEvent === 'done') {
                  if (!finished) { finished = true; onDone?.(payload); }
                } else if (currentEvent === 'error') {
                  if (!finished) { finished = true; onError?.(new Error(payload.message || 'Chat error')); }
                }
              } catch {
                // Skip unparseable data
              }
            }
          }
        }
        // Fallback: if stream ended without a done event, call onDone once
        if (!finished) { onDone?.(); }
      })
      .catch((err) => {
        if (err.name !== 'AbortError') {
          onError?.(err);
        }
      });

    return controller;
  },
};

export default chatService;
