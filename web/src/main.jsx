import React, { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }
  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }
  componentDidCatch(error, errorInfo) {
    console.error("ErrorBoundary caught an error", error, errorInfo);
  }
  render() {
    if (this.state.hasError) {
      return (
        <div style={{ padding: '2rem', color: 'red', background: 'white', minHeight: '100vh', fontFamily: 'monospace' }}>
          <h2 style={{fontSize: '1.5rem', marginBottom: '1rem'}}>React Render Error:</h2>
          <pre style={{whiteSpace: 'pre-wrap', wordBreak: 'break-word'}}>{this.state.error && this.state.error.toString()}</pre>
          {this.state.error && this.state.error.stack && (
            <pre style={{marginTop: '1rem', whiteSpace: 'pre-wrap', wordBreak: 'break-word', fontSize: '0.875rem', color: '#666'}}>
              {this.state.error.stack}
            </pre>
          )}
        </div>
      );
    }
    return this.props.children;
  }
}

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ErrorBoundary>
      <App />
    </ErrorBoundary>
  </StrictMode>,
)
