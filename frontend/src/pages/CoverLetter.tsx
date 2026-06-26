import React, { useEffect, useState } from 'react';
import { RefreshCw, FileText, Copy, Check, Info, Sparkles, Send, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { CandidateProfile, JobMatch } from '../types';

interface CoverLetterProps {
  profile: CandidateProfile | null;
  selectedJobId: number | null;
  selectedJobCompany: string;
  selectedJobTitle: string;
}

export const CoverLetter: React.FC<CoverLetterProps> = ({
  profile,
  selectedJobId,
  selectedJobCompany,
  selectedJobTitle
}) => {
  const [coverLetter, setCoverLetter] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [tone, setTone] = useState<string>('professional');
  const [copied, setCopied] = useState(false);
  const [matches, setMatches] = useState<JobMatch[]>([]);
  const [currentJobId, setCurrentJobId] = useState<number | null>(selectedJobId);
  const [currentJobTitle, setCurrentJobTitle] = useState<string>(selectedJobTitle);
  const [currentJobCompany, setCurrentJobCompany] = useState<string>(selectedJobCompany);
  const [customJobTitle, setCustomJobTitle] = useState<string>('');
  const [customCompanyName, setCustomCompanyName] = useState<string>('');
  const [customJobDesc, setCustomJobDesc] = useState<string>('');
  const [showCustomInput, setShowCustomInput] = useState<boolean>(false);

  // Fetch available matches for selection dropdown
  useEffect(() => {
    const fetchMatches = async () => {
      if (profile) {
        try {
          const res = await api.calculateMatch(profile.id);
          setMatches(res);
        } catch (e) {
          console.error("Failed to fetch matches", e);
        }
      }
    };
    fetchMatches();
  }, [profile]);

  // Sync currentJobId with selectedJobId prop when it changes
  useEffect(() => {
    if (selectedJobId !== null) {
      setCurrentJobId(selectedJobId);
      setCurrentJobTitle(selectedJobTitle);
      setCurrentJobCompany(selectedJobCompany);
      setShowCustomInput(false);
    }
  }, [selectedJobId, selectedJobTitle, selectedJobCompany]);

  const generateLetter = async () => {
    if (!profile) return;
    setLoading(true);
    setCopied(false);
    try {
      const letter = await api.generateCoverLetter(
        profile.id,
        showCustomInput ? undefined : (currentJobId || undefined),
        showCustomInput ? customCompanyName : undefined,
        showCustomInput ? customJobTitle : undefined,
        showCustomInput ? customJobDesc : undefined,
        tone
      );
      setCoverLetter(letter);
    } catch (e) {
      console.error(e);
      setCoverLetter("An error occurred while generating the cover letter. Please check the backend console.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (profile && (currentJobId || showCustomInput)) {
      generateLetter();
    }
  }, [profile, currentJobId, tone]);

  const handleJobChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const value = e.target.value;
    if (value === 'custom') {
      setShowCustomInput(true);
      setCurrentJobId(null);
      setCoverLetter('');
    } else {
      setShowCustomInput(false);
      const matchId = parseInt(value, 10);
      const selectedMatch = matches.find(m => m.job.id === matchId);
      if (selectedMatch) {
        setCurrentJobId(selectedMatch.job.id);
        setCurrentJobTitle(selectedMatch.job.title);
        setCurrentJobCompany(selectedMatch.job.company);
      } else {
        setCurrentJobId(null);
        setCurrentJobTitle('');
        setCurrentJobCompany('');
        setCoverLetter('');
      }
    }
  };

  const handleCopy = () => {
    if (!coverLetter) return;
    navigator.clipboard.writeText(coverLetter);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (!profile) {
    return (
      <div className="page-container">
        <div style={styles.emptyContainer} className="glass-card">
          <FileText size={48} color="#64748b" style={{ marginBottom: '1.5rem' }} />
          <h3 style={{ fontFamily: "'Outfit', sans-serif", fontSize: '1.25rem', color: '#ffffff' }}>No Profile Loaded</h3>
          <p style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '0.5rem', textAlign: 'center', maxWidth: '360px' }}>
            Please upload a resume first to extract your background credentials before drafting an automated cover letter.
          </p>
        </div>
      </div>
    );
  }

  const isFormInvalid = showCustomInput && (!customJobTitle.trim() || !customCompanyName.trim() || !customJobDesc.trim());

  return (
    <div className="page-container">
      {/* Header */}
      <div style={styles.headerRow}>
        <h2 style={styles.pageTitle} className="gradient-text-primary">AI Cover Letter Generator</h2>
        <p style={styles.pageSubtitle}>
          Generate tailored, high-impact cover letters matching your credentials to specific job opportunities.
        </p>
      </div>

      <div style={styles.grid}>
        {/* Left Side: Parameters Form */}
        <div style={styles.leftColumn}>
          <div className="glass-card" style={styles.formCard}>
            <h3 style={styles.cardTitle}>Letter Parameters</h3>
            <p style={styles.cardSubtitle}>Configure job details and writing style.</p>

            {/* Target Job Match Select */}
            <div className="form-group">
              <label>Target Opportunity</label>
              <select 
                className="form-select" 
                value={showCustomInput ? 'custom' : (currentJobId ? currentJobId.toString() : '')}
                onChange={handleJobChange}
              >
                <option value="">-- Select a Matching Job --</option>
                {matches.map((m) => (
                  <option key={m.job.id} value={m.job.id}>
                    {m.job.title} at {m.job.company} ({Math.round(m.total_score)}% Match)
                  </option>
                ))}
                <option value="custom">-- Custom Job Specification --</option>
              </select>
            </div>

            {/* Custom Job Info Fields */}
            {showCustomInput && (
              <div style={styles.customFieldsBlock}>
                <div className="form-group">
                  <label>Company Name</label>
                  <input 
                    type="text" 
                    className="form-input" 
                    placeholder="e.g. Boeing"
                    value={customCompanyName}
                    onChange={(e) => setCustomCompanyName(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label>Job Title</label>
                  <input 
                    type="text" 
                    className="form-input" 
                    placeholder="e.g. Senior CAD Systems Developer"
                    value={customJobTitle}
                    onChange={(e) => setCustomJobTitle(e.target.value)}
                  />
                </div>

                <div className="form-group">
                  <label>Job Description</label>
                  <textarea 
                    className="form-textarea" 
                    placeholder="Paste the primary responsibilities and requirements of the role here..."
                    value={customJobDesc}
                    onChange={(e) => setCustomJobDesc(e.target.value)}
                    style={{ minHeight: '110px' }}
                  />
                </div>
              </div>
            )}

            {/* Tone Selector */}
            <div className="form-group">
              <label>Writing Tone</label>
              <select 
                className="form-select" 
                value={tone}
                onChange={(e) => setTone(e.target.value)}
              >
                <option value="professional">Professional & Balanced</option>
                <option value="enthusiastic">Enthusiastic & High Energy</option>
                <option value="technical">Technical & Detail-Oriented</option>
                <option value="creative">Creative & Narrative-Driven</option>
              </select>
            </div>

            {/* Generate Button */}
            <button 
              className="btn-primary" 
              style={styles.actionBtn}
              onClick={generateLetter}
              disabled={loading || (!currentJobId && !showCustomInput) || isFormInvalid}
            >
              {loading ? <RefreshCw className="animate-spin" size={16} /> : <Send size={16} />}
              Generate Tailored Draft
            </button>
          </div>
        </div>

        {/* Right Side: Generated Cover Letter Preview */}
        <div style={styles.rightColumn}>
          <div className="glass-card" style={styles.previewCard}>
            <div style={styles.previewHeader}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                <Sparkles size={16} color="#8b5cf6" />
                <h3 style={styles.cardTitle}>Generated Draft</h3>
              </div>
              {coverLetter && (
                <button 
                  className="btn-secondary" 
                  onClick={handleCopy} 
                  style={{ padding: '0.4rem 0.8rem', fontSize: '0.8rem', gap: '0.35rem' }}
                >
                  {copied ? <Check size={14} color="#10b981" /> : <Copy size={14} />}
                  <span>{copied ? "Copied!" : "Copy"}</span>
                </button>
              )}
            </div>

            {loading ? (
              <div style={styles.loadingContainer}>
                <RefreshCw className="animate-spin" size={32} color="#8b5cf6" />
                <p style={{ marginTop: '1rem', color: '#64748b' }}>Drafting customized cover letter...</p>
              </div>
            ) : coverLetter ? (
              <div style={styles.letterContainer}>
                <pre style={styles.letterText}>{coverLetter}</pre>
              </div>
            ) : (
              <div style={styles.emptyPreview}>
                <Info size={40} color="#1e293b" style={{ marginBottom: '1rem' }} />
                <h4 style={{ color: '#64748b', fontWeight: 600 }}>Draft Ready to Generate</h4>
                <p style={{ color: '#475569', fontSize: '0.85rem', marginTop: '0.25rem', textAlign: 'center', maxWidth: '300px' }}>
                  Choose an opportunity on the left and click "Generate" to construct your tailored cover letter.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  headerRow: {
    marginBottom: '2rem',
  },
  pageTitle: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.75rem',
    fontWeight: 800,
  },
  pageSubtitle: {
    fontSize: '0.9rem',
    color: '#64748b',
    marginTop: '0.25rem',
  },
  emptyContainer: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '4rem 2rem',
    marginTop: '2rem',
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: '1fr 1.3fr',
    gap: '2rem',
    alignItems: 'stretch',
    minHeight: 'calc(100vh - 200px)',
  },
  leftColumn: {
    display: 'flex',
    flexDirection: 'column',
  },
  formCard: {
    padding: '1.75rem',
    display: 'flex',
    flexDirection: 'column',
    height: '100%',
  },
  cardTitle: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.2rem',
    fontWeight: 700,
    color: '#ffffff',
  },
  cardSubtitle: {
    fontSize: '0.8rem',
    color: '#64748b',
    marginTop: '0.25rem',
    marginBottom: '1.5rem',
  },
  customFieldsBlock: {
    background: 'rgba(255, 255, 255, 0.015)',
    border: '1px solid rgba(255, 255, 255, 0.03)',
    padding: '1rem',
    borderRadius: '8px',
    marginBottom: '1.25rem',
  },
  actionBtn: {
    width: '100%',
    justifyContent: 'center',
    marginTop: 'auto',
    height: '44px',
  },
  rightColumn: {
    display: 'flex',
    flexDirection: 'column',
  },
  previewCard: {
    padding: '1.75rem',
    display: 'flex',
    flexDirection: 'column',
    height: '100%',
  },
  previewHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '1.5rem',
  },
  loadingContainer: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    flex: 1,
  },
  letterContainer: {
    flex: 1,
    overflowY: 'auto',
    maxHeight: '460px',
    paddingRight: '0.5rem',
    background: 'rgba(255, 255, 255, 0.01)',
    border: '1px solid rgba(255, 255, 255, 0.03)',
    borderRadius: '10px',
    padding: '1.25rem',
  },
  letterText: {
    fontFamily: 'var(--font-body)',
    fontSize: '0.875rem',
    color: '#cbd5e1',
    lineHeight: 1.6,
    whiteSpace: 'pre-wrap',
    margin: 0,
  },
  emptyPreview: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    flex: 1,
    padding: '3rem 0',
  }
};
