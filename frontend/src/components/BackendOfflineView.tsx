import React, { useState } from 'react';
import { AlertCircle, Terminal, RefreshCw, Server, Copy, Check } from 'lucide-react';

interface BackendOfflineViewProps {
  onRetry: () => Promise<void>;
}

export const BackendOfflineView: React.FC<BackendOfflineViewProps> = ({ onRetry }) => {
  const [isRetrying, setIsRetrying] = useState(false);
  const [copiedText, setCopiedText] = useState<string | null>(null);

  const handleRetry = async () => {
    setIsRetrying(true);
    // Add a slight delay for better user feedback
    await new Promise((resolve) => setTimeout(resolve, 800));
    try {
      await onRetry();
    } catch (err) {
      console.error("Retry connection failed", err);
    } finally {
      setIsRetrying(false);
    }
  };

  const copyToClipboard = (text: string, label: string) => {
    navigator.clipboard.writeText(text);
    setCopiedText(label);
    setTimeout(() => setCopiedText(null), 2000);
  };

  const localRunCmd = "cd backend\n.\\venv\\Scripts\\activate\nuvicorn app.main:app --reload";
  const dockerRunCmd = "docker-compose up -d --build";

  return (
    <div style={styles.container}>
      <style>{`
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        .spin {
          animation: spin 1s linear infinite;
        }
        @keyframes pulse {
          0%, 100% { opacity: 0.5; transform: scale(0.95); }
          50% { opacity: 0.9; transform: scale(1.08); }
        }
      `}</style>
      <div className="glass-card" style={styles.card}>
        {/* Glow Header */}
        <div style={styles.iconGlowContainer}>
          <div style={styles.pulseGlow}></div>
          <Server size={44} color="#f43f5e" style={styles.icon} />
        </div>

        <h2 style={styles.title}>Backend Service Not Loaded</h2>
        <p style={styles.subtitle}>
          The application could not establish a connection to the FastAPI server at <code style={styles.codeInline}>http://localhost:8000</code>. All AI-powered features and profile synchronizations are suspended until the backend is active.
        </p>

        {/* Action Button */}
        <button 
          onClick={handleRetry} 
          disabled={isRetrying} 
          style={{
            ...styles.retryButton,
            background: isRetrying ? '#1e293b' : 'linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)',
            cursor: isRetrying ? 'not-allowed' : 'pointer'
          }}
        >
          <RefreshCw size={16} className={isRetrying ? "spin" : ""} style={styles.buttonIcon} />
          {isRetrying ? 'Checking Connection...' : 'Retry Connection'}
        </button>

        {/* Troubleshooting Suggestions Section */}
        <div style={styles.divider}></div>
        
        <h3 style={styles.sectionTitle}>Possible Fixes & Suggestions</h3>
        
        <div style={styles.suggestionGrid}>
          {/* Suggestion 1: Local Terminal */}
          <div style={styles.suggestionCard}>
            <div style={styles.suggestionHeader}>
              <Terminal size={18} color="#6366f1" />
              <span style={styles.suggestionTitle}>1. Start Local Server</span>
            </div>
            <p style={styles.suggestionText}>
              Open a new terminal at the project root directory and run the following commands to spin up the FastAPI service:
            </p>
            <div style={styles.codeBlockContainer}>
              <pre style={styles.codeBlock}>{localRunCmd}</pre>
              <button 
                onClick={() => copyToClipboard(localRunCmd, 'local')}
                style={styles.copyButton}
                title="Copy commands"
              >
                {copiedText === 'local' ? <Check size={14} color="#10b981" /> : <Copy size={14} color="#94a3b8" />}
              </button>
            </div>
          </div>

          {/* Suggestion 2: Docker containers */}
          <div style={styles.suggestionCard}>
            <div style={styles.suggestionHeader}>
              <AlertCircle size={18} color="#f59e0b" />
              <span style={styles.suggestionTitle}>2. Run with Docker</span>
            </div>
            <p style={styles.suggestionText}>
              If you prefer running the full containerized environment, ensure your Docker Desktop client is open, and execute:
            </p>
            <div style={styles.codeBlockContainer}>
              <pre style={styles.codeBlock}>{dockerRunCmd}</pre>
              <button 
                onClick={() => copyToClipboard(dockerRunCmd, 'docker')}
                style={styles.copyButton}
                title="Copy commands"
              >
                {copiedText === 'docker' ? <Check size={14} color="#10b981" /> : <Copy size={14} color="#94a3b8" />}
              </button>
            </div>
          </div>
        </div>

        {/* Diagnostic Checklist */}
        <div style={styles.checklistCard}>
          <h4 style={styles.checklistTitle}>Connection Diagnostic Checklist:</h4>
          <ul style={styles.checklist}>
            <li style={styles.checklistItem}>
              <span style={styles.bullet}>&bull;</span>
              <span><strong>Port Conflict:</strong> Confirm that another process is not occupying port <code>8000</code>.</span>
            </li>
            <li style={styles.checklistItem}>
              <span style={styles.bullet}>&bull;</span>
              <span><strong>Database Offline:</strong> Check if your PostgreSQL database service is running and accessible from the backend.</span>
            </li>
            <li style={styles.checklistItem}>
              <span style={styles.bullet}>&bull;</span>
              <span><strong>Virtual Environment:</strong> Ensure dependencies in <code>backend/requirements.txt</code> are installed in your virtual env.</span>
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  container: {
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    minHeight: '80vh',
    padding: '2rem',
  },
  card: {
    maxWidth: '780px',
    width: '100%',
    padding: '3rem 2.5rem',
    borderRadius: '16px',
    background: 'rgba(15, 23, 42, 0.4)',
    border: '1px solid rgba(244, 63, 94, 0.15)',
    boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.5), 0 10px 10px -5px rgba(0, 0, 0, 0.4)',
    textAlign: 'center',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
  },
  iconGlowContainer: {
    position: 'relative',
    width: '80px',
    height: '80px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    marginBottom: '1.5rem',
  },
  pulseGlow: {
    position: 'absolute',
    width: '100%',
    height: '100%',
    borderRadius: '50%',
    background: 'rgba(244, 63, 94, 0.2)',
    filter: 'blur(12px)',
    animation: 'pulse 2s infinite ease-in-out',
  },
  icon: {
    zIndex: 1,
  },
  title: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.75rem',
    fontWeight: 700,
    color: '#ffffff',
    marginBottom: '0.75rem',
    letterSpacing: '-0.02em',
  },
  subtitle: {
    fontSize: '0.95rem',
    color: '#94a3b8',
    lineHeight: 1.6,
    maxWidth: '620px',
    marginBottom: '2rem',
  },
  codeInline: {
    background: 'rgba(244, 63, 94, 0.1)',
    color: '#f43f5e',
    padding: '0.2rem 0.4rem',
    borderRadius: '4px',
    fontFamily: 'monospace',
    fontWeight: 600,
  },
  retryButton: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '0.5rem',
    color: '#ffffff',
    border: 'none',
    borderRadius: '8px',
    padding: '0.75rem 1.75rem',
    fontSize: '0.95rem',
    fontWeight: 600,
    boxShadow: '0 4px 12px rgba(99, 102, 241, 0.25)',
    transition: 'all 0.2s ease',
  },
  buttonIcon: {
    transition: 'transform 0.2s ease',
  },
  divider: {
    width: '100%',
    height: '1px',
    background: 'linear-gradient(90deg, transparent 0%, rgba(255,255,255,0.06) 50%, transparent 100%)',
    margin: '2.5rem 0 2rem 0',
  },
  sectionTitle: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.2rem',
    fontWeight: 600,
    color: '#f8fafc',
    marginBottom: '1.25rem',
    alignSelf: 'flex-start',
  },
  suggestionGrid: {
    display: 'grid',
    gridTemplateColumns: '1fr 1fr',
    gap: '1.5rem',
    width: '100%',
    marginBottom: '2rem',
  },
  suggestionCard: {
    background: 'rgba(30, 41, 59, 0.2)',
    border: '1px solid rgba(255, 255, 255, 0.03)',
    borderRadius: '12px',
    padding: '1.25rem',
    textAlign: 'left',
    display: 'flex',
    flexDirection: 'column',
  },
  suggestionHeader: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.5rem',
    marginBottom: '0.75rem',
  },
  suggestionTitle: {
    fontWeight: 600,
    fontSize: '0.95rem',
    color: '#f1f5f9',
  },
  suggestionText: {
    fontSize: '0.8rem',
    color: '#94a3b8',
    lineHeight: 1.5,
    marginBottom: '1rem',
    flexGrow: 1,
  },
  codeBlockContainer: {
    position: 'relative',
    background: '#0b0f19',
    borderRadius: '6px',
    border: '1px solid rgba(255,255,255,0.05)',
  },
  codeBlock: {
    margin: 0,
    padding: '0.85rem 2.5rem 0.85rem 0.85rem',
    fontFamily: 'Consolas, monospace',
    fontSize: '0.75rem',
    color: '#38bdf8',
    overflowX: 'auto',
    whiteSpace: 'pre-wrap',
    lineHeight: 1.4,
  },
  copyButton: {
    position: 'absolute',
    top: '50%',
    right: '8px',
    transform: 'translateY(-50%)',
    background: 'rgba(255,255,255,0.02)',
    border: '1px solid rgba(255,255,255,0.06)',
    borderRadius: '4px',
    width: '26px',
    height: '26px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    cursor: 'pointer',
    transition: 'all 0.15s ease',
  },
  checklistCard: {
    width: '100%',
    background: 'rgba(244, 63, 94, 0.03)',
    border: '1px solid rgba(244, 63, 94, 0.08)',
    borderRadius: '10px',
    padding: '1.25rem',
    textAlign: 'left',
  },
  checklistTitle: {
    fontSize: '0.85rem',
    fontWeight: 700,
    color: '#f43f5e',
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
    marginBottom: '0.75rem',
  },
  checklist: {
    listStyleType: 'none',
    padding: 0,
    margin: 0,
    display: 'flex',
    flexDirection: 'column',
    gap: '0.5rem',
  },
  checklistItem: {
    display: 'flex',
    alignItems: 'flex-start',
    gap: '0.5rem',
    fontSize: '0.85rem',
    color: '#94a3b8',
    lineHeight: 1.4,
  },
  bullet: {
    color: '#f43f5e',
    fontWeight: 'bold',
  }
};
