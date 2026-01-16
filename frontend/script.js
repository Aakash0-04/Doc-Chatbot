class FreeChatbot {
    constructor() {
        // ✅ This automatically works for both localhost and Render
        this.backendUrl = window.location.protocol === 'file:' ? 
            'http://localhost:5000' : '';  // If opened as file (local), use localhost, otherwise relative URL
        
        // Alternative: Simple relative URL (works on Render and when served by Flask)
        // this.backendUrl = '';  // Just use empty string
        
        this.setupEventListeners();
    }
    
    setupEventListeners() {
        // Load document button
        document.getElementById('loadBtn').addEventListener('click', () => this.loadDocument());
        
        // Ask button
        document.getElementById('askBtn').addEventListener('click', () => this.askQuestion());
        
        // Clear chat button
        document.getElementById('clearBtn').addEventListener('click', () => this.clearChat());
        
        // Enter key in question input
        document.getElementById('question').addEventListener('keypress', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.askQuestion();
            }
        });
        
        // Enter key in URL input
        document.getElementById('docUrl').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.loadDocument();
            }
        });
    }
    
    async loadDocument() {
        const url = document.getElementById('docUrl').value.trim();
        const statusDiv = document.getElementById('status');
        
        if (!url) {
            this.showStatus('Please enter a Google Docs URL', 'error');
            return;
        }
        
        if (!url.includes('docs.google.com/document/d/')) {
            this.showStatus('Please enter a valid Google Docs URL', 'error');
            return;
        }
        
        this.showStatus('📥 Loading document... This may take a moment', 'info');
        document.getElementById('loadBtn').disabled = true;
        
        try {
            // ✅ Using relative path - will work on Render
            const response = await fetch(`${this.backendUrl}/load`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: url })
            });
            
            const data = await response.json();
            
            if (data.success) {
                this.showStatus(`✅ ${data.message}`, 'success');
                
                // Enable chat
                document.getElementById('question').disabled = false;
                document.getElementById('askBtn').disabled = false;
                document.getElementById('question').focus();
                
                // Add success message
                this.addMessage(
                    `✅ Document loaded successfully! I've processed ${data.chunks} sections. Ask me anything about the content.`,
                    'bot'
                );
            } else {
                this.showStatus(`❌ Error: ${data.error}`, 'error');
            }
        } catch (error) {
            this.showStatus(`❌ Cannot connect to server. ${error.message}`, 'error');
            console.error('Error:', error);
        } finally {
            document.getElementById('loadBtn').disabled = false;
        }
    }
    
    async askQuestion() {
        const input = document.getElementById('question');
        const question = input.value.trim();
        
        if (!question) return;
        
        // Add user message
        this.addMessage(question, 'user');
        input.value = '';
        
        // Show typing indicator
        const typingId = this.showTyping();
        
        try {
            // ✅ Using relative path - will work on Render
            const response = await fetch(`${this.backendUrl}/ask`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ question: question })
            });
            
            const data = await response.json();
            this.removeTyping(typingId);
            
            if (data.success) {
                let sectionsHtml = '';
                if (data.sections && data.sections.length > 0) {
                    sectionsHtml = `<div class="sections">📚 Sources: ${data.sections.join(', ')}</div>`;
                }
                
                this.addMessage(data.answer + sectionsHtml, 'bot');
            } else {
                this.addMessage(`❌ Error: ${data.error}`, 'bot');
            }
        } catch (error) {
            this.removeTyping(typingId);
            this.addMessage('❌ Network error. Please try again.', 'bot');
        }
    }
    
    addMessage(text, sender) {
        const chatDiv = document.getElementById('chatMessages');
        const avatar = sender === 'bot' ? '🤖' : '👤';
        
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${sender}`;
        messageDiv.innerHTML = `
            <div class="avatar">${avatar}</div>
            <div class="content">
                <p>${this.formatText(text)}</p>
            </div>
        `;
        
        chatDiv.appendChild(messageDiv);
        chatDiv.scrollTop = chatDiv.scrollHeight;
    }
    
    formatText(text) {
        return text
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\n/g, '<br>')
            .replace(/Section (\d+)/g, '<strong>Section $1</strong>');
    }
    
    showTyping() {
        const chatDiv = document.getElementById('chatMessages');
        const typingDiv = document.createElement('div');
        typingDiv.id = 'typing-indicator';
        typingDiv.className = 'message bot';
        typingDiv.innerHTML = `
            <div class="avatar">🤖</div>
            <div class="content">
                <p><i>AI is thinking...</i></p>
            </div>
        `;
        
        chatDiv.appendChild(typingDiv);
        chatDiv.scrollTop = chatDiv.scrollHeight;
        return 'typing-indicator';
    }
    
    removeTyping(id) {
        const element = document.getElementById(id);
        if (element) element.remove();
    }
    
    showStatus(message, type) {
        const statusDiv = document.getElementById('status');
        statusDiv.innerHTML = message;
        statusDiv.className = `status ${type}`;
    }
    
    async clearChat() {
        if (confirm('Clear all chat messages?')) {
            const chatDiv = document.getElementById('chatMessages');
            // Keep only first message
            const firstMessage = chatDiv.children[0];
            chatDiv.innerHTML = '';
            chatDiv.appendChild(firstMessage);
            
            // Clear backend history
            try {
                await fetch(`${this.backendUrl}/clear`, { method: 'POST' });
                this.addMessage('Chat history cleared. Ready for new questions!', 'bot');
            } catch (error) {
                console.error('Error clearing history:', error);
            }
        }
    }
}

// Start chatbot when page loads
window.addEventListener('DOMContentLoaded', () => {
    window.chatbot = new FreeChatbot();
});