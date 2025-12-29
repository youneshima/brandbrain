import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import { chatWithBrand } from '../api';
import './ChatInterface.css';

function ChatInterface({ brandId, brandSoul, disabled }) {
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const messagesEndRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!input.trim() || !brandId || disabled) return;

        const userMessage = input.trim();
        setInput('');
        setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
        setLoading(true);

        try {
            const response = await chatWithBrand(brandId, userMessage);
            setMessages(prev => [...prev, {
                role: 'assistant',
                content: response.response,
                meta: {
                    hops: response.hops_taken,
                    score: response.max_score,
                    chunks: response.chunks_used,
                    memories: response.memories_used,
                }
            }]);
        } catch (err) {
            setMessages(prev => [...prev, {
                role: 'error',
                content: `Error: ${err.message}`
            }]);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className={`chat-interface ${disabled ? 'disabled' : ''}`}>
            <h3>
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ marginRight: '8px', verticalAlign: 'text-bottom' }}><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
                Chat with Brand
            </h3>

            {disabled && (
                <div className="chat-disabled-notice">
                    <p>
                        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ marginRight: '6px', verticalAlign: '-2px' }}><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>
                        Upload documents and finalize the brand to start chatting.
                    </p>
                </div>
            )}

            <div className="messages-container">
                {messages.length === 0 && !disabled && (
                    <div className="empty-state">
                        <p>Ask anything about this brand!</p>
                    </div>
                )}

                {messages.map((msg, idx) => (
                    <div key={idx} className={`message ${msg.role}`}>
                        <div className="message-content">
                            <ReactMarkdown>{msg.content}</ReactMarkdown>
                        </div>
                        {msg.meta && (
                            <div className="message-meta">
                                Hops: {msg.meta.hops} | Score: {msg.meta.score.toFixed(2)} |
                                Context: {msg.meta.chunks + msg.meta.memories} items
                            </div>
                        )}
                    </div>
                ))}

                {loading && (
                    <div className="message assistant loading">
                        <div className="typing-indicator">
                            <span></span><span></span><span></span>
                        </div>
                    </div>
                )}

                <div ref={messagesEndRef} />
            </div>

            <form onSubmit={handleSubmit} className="chat-input-form">
                <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    placeholder={disabled ? 'Finalize brand first...' : 'Type your message...'}
                    disabled={disabled || loading}
                />
                <button type="submit" disabled={disabled || loading || !input.trim()}>
                    Send
                </button>
            </form>
        </div>
    );
}

export default ChatInterface;
