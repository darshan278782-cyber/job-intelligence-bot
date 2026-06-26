import React, { useEffect, useState } from 'react';
import { RefreshCw, HelpCircle, ChevronDown, ChevronUp, Star, Award, BookOpen, AlertCircle } from 'lucide-react';
import { api } from '../services/api';
import { CandidateProfile, JobMatch } from '../types';

interface InterviewPrepProps {
  profile: CandidateProfile | null;
  selectedJobId: number | null;
  selectedJobCompany: string;
  selectedJobTitle: string;
}

export const InterviewPrep: React.FC<InterviewPrepProps> = ({
  profile,
  selectedJobId,
  selectedJobCompany,
  selectedJobTitle
}) => {
  const [questions, setQuestions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [difficulty, setDifficulty] = useState<string>('intermediate');
  const [expandedIndex, setExpandedIndex] = useState<number | null>(null);
  const [matches, setMatches] = useState<JobMatch[]>([]);
  const [currentJobId, setCurrentJobId] = useState<number | null>(selectedJobId);
  const [currentJobTitle, setCurrentJobTitle] = useState<string>(selectedJobTitle);
  const [currentJobCompany, setCurrentJobCompany] = useState<string>(selectedJobCompany);
  const [customJobDesc, setCustomJobDesc] = useState<string>('');
  const [showCustomInput, setShowCustomInput] = useState<boolean>(false);
  const [regenerating, setRegenerating] = useState<boolean>(false);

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

  const loadQuestions = async () => {
    if (!profile) return;
    setLoading(true);
    try {
      const qList = await api.getInterviewPrep(
        profile.id,
        showCustomInput ? undefined : (currentJobId || undefined),
        showCustomInput ? customJobDesc : undefined,
        difficulty
      );
      setQuestions(qList);
      setExpandedIndex(null);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadQuestions();
  }, [profile, currentJobId, difficulty]);

  const handleRegenerate = async () => {
    setRegenerating(true);
    await loadQuestions();
    setRegenerating(false);
  };

  const toggleExpand = (index: number) => {
    setExpandedIndex(expandedIndex === index ? null : index);
  };

  const handleJobChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const value = e.target.value;
    if (value === 'custom') {
      setShowCustomInput(true);
      setCurrentJobId(null);
    } else if (value === 'generic') {
      setShowCustomInput(false);
      setCurrentJobId(null);
      setCurrentJobTitle('');
      setCurrentJobCompany('');
    } else {
      setShowCustomInput(false);
      const matchId = parseInt(value, 10);
      const selectedMatch = matches.find(m => m.job.id === matchId);
      if (selectedMatch) {
        setCurrentJobId(selectedMatch.job.id);
        setCurrentJobTitle(selectedMatch.job.title);
        setCurrentJobCompany(selectedMatch.job.company);
      }
    }
  };

  if (!profile) {
    return (
      <div className="page-container">
        <div style={styles.emptyContainer} className="glass-card">
          <HelpCircle size={48} color="#64748b" style={{ marginBottom: '1.5rem' }} />
          <h3 style={{ fontFamily: "'Outfit', sans-serif", fontSize: '1.25rem', color: '#ffffff' }}>No Profile Loaded</h3>
          <p style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '0.5rem', textAlign: 'center', maxWidth: '360px' }}>
            Please upload a resume first to extract your skills and work history before generating tailored interview questions.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container">
      {/* Header */}
      <div style={styles.headerRow}>
        <h2 style={styles.pageTitle} className="gradient-text-primary">AI Interview Prep Assistant</h2>
        <p style={styles.pageSubtitle}>
          Tailored behavioral & technical interview questions based on your profile and target job roles.
        </p>
      </div>

      {/* Controls Panel */}
      <div className="glass-card" style={styles.controlsCard}>
        <div style={styles.controlsGrid}>
          {/* Target Job Context */}
          <div className="form-group" style={{ margin: 0, flex: 2 }}>
            <label>Target Job Context</label>
            <select 
              className="form-select" 
              value={showCustomInput ? 'custom' : (currentJobId ? currentJobId.toString() : 'generic')}
              onChange={handleJobChange}
            >
              <option value="generic">Generic Industry Assessment (Profile-based)</option>
              {matches.map((m) => (
                <option key={m.job.id} value={m.job.id}>
                  {m.job.title} at {m.job.company} ({Math.round(m.total_score)}% Match)
                </option>
              ))}
              <option value="custom">-- Add Custom Job Description --</option>
            </select>
          </div>

          {/* Difficulty Selection */}
          <div className="form-group" style={{ margin: 0, flex: 1 }}>
            <label>Difficulty Level</label>
            <select 
              className="form-select" 
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
            >
              <option value="easy">Easy (Foundational)</option>
              <option value="intermediate">Intermediate (Experienced)</option>
              <option value="hard">Hard (Lead/Principal)</option>
            </select>
          </div>

          {/* Action Button */}
          <div style={styles.btnWrapper}>
            <button 
              className="btn-primary" 
              onClick={handleRegenerate}
              disabled={loading || regenerating || (showCustomInput && !customJobDesc.trim())}
              style={{ height: '42px', width: '100%', justifyContent: 'center' }}
            >
              {loading || regenerating ? (
                <RefreshCw className="animate-spin" size={16} />
              ) : (
                <RefreshCw size={16} />
              )}
              <span>Regenerate Q&A</span>
            </button>
          </div>
        </div>

        {/* Custom Job Description Area */}
        {showCustomInput && (
          <div style={{ marginTop: '1rem' }} className="form-group">
            <label>Paste Custom Job Description</label>
            <textarea
              className="form-textarea"
              placeholder="Paste the target job description here to generate highly aligned, custom interview preparation questions..."
              value={customJobDesc}
              onChange={(e) => setCustomJobDesc(e.target.value)}
              style={{ minHeight: '100px' }}
            />
          </div>
        )}
      </div>

      {/* Questions List */}
      {loading ? (
        <div style={styles.loadingContainer}>
          <RefreshCw className="animate-spin" size={32} color="#8b5cf6" />
          <p style={{ marginTop: '1rem', color: '#64748b' }}>Generating tailored interview simulation...</p>
        </div>
      ) : (
        <div style={styles.questionsContainer}>
          {questions.length === 0 ? (
            <div className="glass-card" style={styles.noDataCard}>
              <AlertCircle size={36} color="#475569" />
              <p style={{ color: '#94a3b8', fontSize: '0.9rem', marginTop: '0.75rem' }}>No questions generated. Try changing parameters or clicking Regenerate.</p>
            </div>
          ) : (
            questions.map((item, idx) => {
              const isExpanded = expandedIndex === idx;
              return (
                <div 
                  key={idx} 
                  className="glass-card" 
                  style={{ 
                    ...styles.questionCard, 
                    ...(isExpanded ? styles.questionCardExpanded : {}) 
                  }}
                >
                  <div style={styles.cardHeader} onClick={() => toggleExpand(idx)}>
                    <div style={styles.headerLeft}>
                      <span style={styles.indexNumber}>0{idx + 1}</span>
                      <div>
                        <h3 style={styles.questionText}>{item.question}</h3>
                        <div style={styles.badgeRow}>
                          <span style={{ 
                            ...styles.badge, 
                            color: item.type === 'technical' ? '#0ea5e9' : '#8b5cf6',
                            background: item.type === 'technical' ? 'rgba(14, 165, 233, 0.08)' : 'rgba(139, 92, 246, 0.08)',
                            borderColor: item.type === 'technical' ? 'rgba(14, 165, 233, 0.15)' : 'rgba(139, 92, 246, 0.15)'
                          }}>
                            {item.type}
                          </span>
                          <span style={{ 
                            ...styles.badge, 
                            color: item.difficulty === 'hard' ? '#ef4444' : item.difficulty === 'medium' ? '#f59e0b' : '#10b981',
                            background: item.difficulty === 'hard' ? 'rgba(239, 68, 68, 0.08)' : item.difficulty === 'medium' ? 'rgba(245, 158, 11, 0.08)' : 'rgba(16, 185, 129, 0.08)',
                            borderColor: item.difficulty === 'hard' ? 'rgba(239, 68, 68, 0.15)' : item.difficulty === 'medium' ? 'rgba(245, 158, 11, 0.15)' : 'rgba(16, 185, 129, 0.15)'
                          }}>
                            {item.difficulty}
                          </span>
                        </div>
                      </div>
                    </div>
                    <button style={styles.toggleBtn}>
                      {isExpanded ? <ChevronUp size={20} /> : <ChevronDown size={20} />}
                    </button>
                  </div>

                  {isExpanded && (
                    <div style={styles.cardContent}>
                      {/* Divider */}
                      <div style={styles.divider} />

                      {/* Guideline */}
                      <div style={styles.sectionBlock}>
                        <h4 style={styles.sectionTitle}>
                          <Star size={14} color="#8b5cf6" /> Answer Formulation Guideline
                        </h4>
                        <p style={styles.sectionText}>{item.answer_guideline}</p>
                      </div>

                      {/* Ideal Answer */}
                      <div style={styles.sectionBlock}>
                        <h4 style={styles.sectionTitle}>
                          <BookOpen size={14} color="#10b981" /> Ideal Response
                        </h4>
                        <div style={styles.answerContainer}>
                          <p style={styles.answerText}>{item.ideal_answer}</p>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      )}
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
  controlsCard: {
    padding: '1.25rem 1.5rem',
    marginBottom: '2.5rem',
  },
  controlsGrid: {
    display: 'flex',
    gap: '1.25rem',
    alignItems: 'flex-end',
    flexWrap: 'wrap',
  },
  btnWrapper: {
    flex: 1,
    minWidth: '160px',
  },
  loadingContainer: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    height: '40vh',
  },
  questionsContainer: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1.25rem',
  },
  questionCard: {
    padding: '1.5rem',
    transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
    border: '1px solid rgba(255, 255, 255, 0.04)',
  },
  questionCardExpanded: {
    borderColor: 'rgba(139, 92, 246, 0.15)',
    boxShadow: '0 8px 32px 0 rgba(139, 92, 246, 0.05)',
  },
  cardHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    cursor: 'pointer',
  },
  headerLeft: {
    display: 'flex',
    gap: '1.25rem',
    alignItems: 'flex-start',
    flex: 1,
  },
  indexNumber: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1rem',
    fontWeight: 800,
    color: '#8b5cf6',
    background: 'rgba(139, 92, 246, 0.08)',
    border: '1px solid rgba(139, 92, 246, 0.15)',
    padding: '0.25rem 0.5rem',
    borderRadius: '6px',
    lineHeight: 1,
    marginTop: '2px',
  },
  questionText: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.05rem',
    fontWeight: 700,
    color: '#ffffff',
    lineHeight: 1.4,
  },
  badgeRow: {
    display: 'flex',
    gap: '0.5rem',
    marginTop: '0.5rem',
  },
  badge: {
    fontSize: '0.7rem',
    fontWeight: 700,
    padding: '0.15rem 0.5rem',
    borderRadius: '4px',
    textTransform: 'uppercase',
    letterSpacing: '0.03em',
    border: '1px solid',
  },
  toggleBtn: {
    background: 'transparent',
    border: 'none',
    color: '#64748b',
    cursor: 'pointer',
    padding: '0.25rem',
  },
  cardContent: {
    marginTop: '1.25rem',
  },
  divider: {
    height: '1px',
    background: 'rgba(255, 255, 255, 0.05)',
    marginBottom: '1.25rem',
  },
  sectionBlock: {
    marginBottom: '1.25rem',
  },
  sectionTitle: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.4rem',
    fontSize: '0.85rem',
    fontWeight: 700,
    color: '#cbd5e1',
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
    marginBottom: '0.5rem',
  },
  sectionText: {
    fontSize: '0.85rem',
    color: '#94a3b8',
    lineHeight: 1.5,
  },
  answerContainer: {
    background: 'rgba(255, 255, 255, 0.015)',
    border: '1px solid rgba(255, 255, 255, 0.03)',
    borderRadius: '8px',
    padding: '1rem',
    marginTop: '0.25rem',
  },
  answerText: {
    fontSize: '0.85rem',
    color: '#cbd5e1',
    lineHeight: 1.6,
  },
  noDataCard: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    padding: '3rem',
  }
};
