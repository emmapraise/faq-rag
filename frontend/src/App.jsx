import { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Sparkles, Loader2 } from 'lucide-react';
import './index.css';

function App() {
  const [messages, setMessages] = useState([
    { role: 'agent', content: "Hello! I'm Zoey, your EClinic support assistant. How can I help you today?" }
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!inputValue.trim()) return;

    const userQuestion = inputValue.trim();
    setInputValue('');
    setMessages(prev => [...prev, { role: 'user', content: userQuestion }]);
    setIsLoading(true);

    try {
      const response = await fetch('http://localhost:8000/api/ask', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ question: userQuestion }),
      });

      if (!response.ok) {
        throw new Error('Network response was not ok');
      }

      const data = await response.json();
      setMessages(prev => [...prev, { role: 'agent', content: data.answer }]);
    } catch (error) {
      console.error('Error fetching response:', error);
      setMessages(prev => [...prev, { role: 'agent', content: "I'm sorry, I am having trouble connecting to my database right now. Please try again later." }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="app-wrapper" style={styles.wrapper}>
      <div className="glass-container" style={styles.chatContainer}>
        
        {/* Header */}
        <header style={styles.header}>
          <div style={styles.headerTitle}>
            <div style={styles.iconContainer}>
              <Sparkles size={20} color="var(--primary-glow)" />
            </div>
            <div>
              <h1 style={styles.title}>EClinic Assistant</h1>
              <p style={styles.subtitle}>Powered by Zoey AI</p>
            </div>
          </div>
        </header>

        {/* Chat Area */}
        <div style={styles.messageList}>
          {messages.map((msg, idx) => (
            <div 
              key={idx} 
              className="animate-fade-in"
              style={{
                ...styles.messageWrapper,
                justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start'
              }}
            >
              {msg.role === 'agent' && (
                <div style={styles.avatarAgent}>
                  <Bot size={18} color="white" />
                </div>
              )}
              
              <div style={{
                ...styles.bubble,
                background: msg.role === 'user' ? 'var(--user-bubble)' : 'var(--agent-bubble)',
                borderBottomRightRadius: msg.role === 'user' ? '4px' : '16px',
                borderBottomLeftRadius: msg.role === 'agent' ? '4px' : '16px',
              }}>
                <p style={styles.messageText}>{msg.content}</p>
              </div>

              {msg.role === 'user' && (
                <div style={styles.avatarUser}>
                  <User size={18} color="white" />
                </div>
              )}
            </div>
          ))}
          
          {isLoading && (
            <div className="animate-fade-in" style={{ ...styles.messageWrapper, justifyContent: 'flex-start' }}>
              <div style={styles.avatarAgent}>
                <Bot size={18} color="white" />
              </div>
              <div style={{...styles.bubble, background: 'var(--agent-bubble)'}}>
                <Loader2 size={18} color="var(--primary-accent)" style={styles.spinner} />
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <form onSubmit={handleSubmit} style={styles.inputArea}>
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder="Ask about payments, appointments, tasks..."
            style={styles.input}
            disabled={isLoading}
          />
          <button 
            type="submit" 
            style={{
              ...styles.sendButton,
              opacity: (!inputValue.trim() || isLoading) ? 0.5 : 1,
              cursor: (!inputValue.trim() || isLoading) ? 'not-allowed' : 'pointer'
            }}
            disabled={!inputValue.trim() || isLoading}
          >
            <Send size={18} color="white" />
          </button>
        </form>

      </div>
    </div>
  );
}

// Inline styles combined with index.css variables for modern look
const styles = {
  wrapper: {
    width: '100%',
    maxWidth: '900px',
    height: '90vh',
    display: 'flex',
    flexDirection: 'column',
  },
  chatContainer: {
    display: 'flex',
    flexDirection: 'column',
    height: '100%',
    overflow: 'hidden',
    position: 'relative',
  },
  header: {
    padding: '20px 24px',
    borderBottom: '1px solid var(--glass-border)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  headerTitle: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  iconContainer: {
    width: '40px',
    height: '40px',
    borderRadius: '12px',
    background: 'rgba(139, 92, 246, 0.1)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  title: {
    fontSize: '18px',
    fontWeight: '600',
    color: 'var(--text-primary)',
    margin: 0,
    letterSpacing: '0.5px',
  },
  subtitle: {
    fontSize: '13px',
    color: 'var(--text-secondary)',
    margin: 0,
    marginTop: '2px',
  },
  messageList: {
    flex: 1,
    overflowY: 'auto',
    padding: '24px',
    display: 'flex',
    flexDirection: 'column',
    gap: '20px',
  },
  messageWrapper: {
    display: 'flex',
    alignItems: 'flex-end',
    gap: '12px',
    width: '100%',
  },
  avatarAgent: {
    width: '32px',
    height: '32px',
    borderRadius: '10px',
    background: 'rgba(255, 255, 255, 0.1)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    flexShrink: 0,
  },
  avatarUser: {
    width: '32px',
    height: '32px',
    borderRadius: '10px',
    background: 'var(--primary-accent)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    flexShrink: 0,
  },
  bubble: {
    maxWidth: '75%',
    padding: '14px 18px',
    borderRadius: '16px',
    border: '1px solid var(--glass-border)',
    boxShadow: '0 4px 15px rgba(0,0,0,0.1)',
  },
  messageText: {
    fontSize: '14.5px',
    lineHeight: '1.5',
    color: 'var(--text-primary)',
    whiteSpace: 'pre-wrap',
  },
  inputArea: {
    padding: '20px',
    borderTop: '1px solid var(--glass-border)',
    display: 'flex',
    gap: '12px',
    background: 'rgba(0, 0, 0, 0.2)',
  },
  input: {
    flex: 1,
    background: 'rgba(255, 255, 255, 0.05)',
    border: '1px solid var(--glass-border)',
    borderRadius: '12px',
    padding: '0 20px',
    color: 'var(--text-primary)',
    fontSize: '15px',
    fontFamily: 'inherit',
    outline: 'none',
    transition: 'var(--transition-fast)',
  },
  sendButton: {
    width: '50px',
    height: '50px',
    borderRadius: '12px',
    border: 'none',
    background: 'var(--primary-accent)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    transition: 'var(--transition-fast)',
    boxShadow: '0 0 15px rgba(139, 92, 246, 0.3)',
  },
  spinner: {
    animation: 'spin 1s linear infinite',
  }
};

export default App;
