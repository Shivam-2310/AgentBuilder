import api from './api';

/**
 * Orchestrator SSE client — connects to the conversational builder.
 */
const orchestratorService = {
  /**
   * Start a streaming chat with the orchestrator.
   *
   * @param {string} message - User's message
   * @param {string} sessionId - Session ID (persists across messages)
   * @param {function} onToken - Called with each token string
   * @param {function} onDone - Called when stream completes
   * @param {function} onError - Called on error
   * @returns {AbortController} - Use .abort() to cancel
   */
  streamChat(message, sessionId, { onToken, onDone, onError }) {
    const controller = new AbortController();
    const token = api.getAccessToken();

    fetch(`${api.baseUrl}/orchestrator/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ message, session_id: sessionId }),
      signal: controller.signal,
    })
      .then(async (response) => {
        if (!response.ok) {
          const err = await response.json().catch(() => ({}));
          onError?.(new Error(err.detail || `HTTP ${response.status}`));
          return;
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = '';

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split('\n');
          buffer = lines.pop() || '';

          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6));
                if (data.text !== undefined) {
                  onToken?.(data.text);
                }
              } catch {
                // Skip non-JSON lines
              }
            } else if (line.startsWith('event: done')) {
              // done event handled when we get the data line
            }
          }
        }
        onDone?.();
      })
      .catch((err) => {
        if (err.name !== 'AbortError') {
          onError?.(err);
        }
      });

    return controller;
  },

  async getSession(sessionId) {
    return api.get(`/orchestrator/sessions/${sessionId}`, true);
  },
};

export default orchestratorService;
