import React, { useEffect, useState } from 'react';
import { RefreshCw, Award, Info, FileText, AlertTriangle, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { CandidateProfile } from '../types';
import { MatchGauge } from '../components/MatchGauge';

interface ATSScoreProps {
  profile: CandidateProfile | null;
  selectedJobId: number | null;
  selectedJobCompany: string;
  selectedJobTitle: string;
}

export const ATSScore: React.FC<ATSScoreProps> = ({
  profile,
  selectedJobId,
  selectedJobCompany,
  selectedJobTitle
}) => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchAtsScore = async () => {
      if (profile) {
        setLoading(true);
        try {
          const report = await api.getAtsScore(profile.id, selectedJobId || undefined);
          setData(report);
        } catch (e) {
          console.error(e);
        } finally {
          setLoading(false);
        }
      }
    };
    fetchAtsScore();
  }, [profile, selectedJobId]);

  if (loading) {
    return (
      <div style={styles.loadingContainer}>
        <RefreshCw className="animate-spin" size={32} color="#8b5cf6" />
        <p style={{ marginTop: '1rem', color: '#64748b' }}>Running AI ATS Scanner...</p>
      </div>
    );
  }

  const score = data?.ats_score || 0;
  const keywords = data?.keyword_density || {};
  const formatting = data?.formatting_issues || [];
  const recommendations = data?.recommendations || [];
  const missing = data?.missing_keywords || [];

  return (
    <div className="page-container">
      {/* Header */}
      <div style={styles.headerRow}>
        <h2 style={styles.pageTitle} className="gradient-text-primary">AI ATS Compatibility & Optimizer</h2>
        <p style={styles.pageSubtitle}>
          {selectedJobId 
            ? `Scoring your resume compatibility against: ${selectedJobTitle} at ${selectedJobCompany}` 
            : "Generic ATS compatibility assessment based on industry standard parsers."}
        </p>
      </div>

      <div style={styles.grid}>
        {/* Left Side: Score Wheel & Formatting Diagnostics */}
        <div style={styles.leftColumn}>
          {/* Big Score Card */}
          <div className="glass-card" style={styles.scoreCard}>
            <MatchGauge score={score} size={150} strokeWidth={12} fontSize="2.5rem" showLabel={false} />
            <div style={styles.scoreTextContainer}>
              <h3 style={styles.scoreGradeText}>
                {score >= 90 ? "Excellent Match" : score >= 75 ? "Strong Match" : score >= 60 ? "Good Match" : "Optimizations Needed"}
              </h3>
              <p style={styles.scoreDescription}>
                This score represents how well your resume matches the job requirements under standard ATS parser algorithms.
              </p>
            </div>
          </div>

          {/* Formatting Diagnostics */}
          <div className="glass-card" style={styles.formattingCard}>
            <h3 style={styles.blockTitle}>
              <AlertTriangle size={16} color="#ef4444" /> Structural & Formatting Diagnostics
            </h3>
            <p style={styles.blockSubtitle}>Issues that might prevent standard ATS parsers from reading your CV correctly.</p>
            
            <div style={styles.formattingList}>
              {formatting.map((issue: string, idx: number) => (
                <div key={idx} style={styles.formattingRow}>
                  <div style={styles.bulletPoint} />
                  <p style={styles.formattingText}>{issue}</p>
                </div>
              ))}
              {formatting.length === 0 && (
                <div style={styles.successRow}>
                  <ShieldCheck size={18} color="#10b981" />
                  <span style={{ color: '#10b981', fontWeight: 600 }}>Your resume structure is fully ATS-compliant. No formatting issues detected!</span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right Side: Keyword Analysis & Action Plan */}
        <div style={styles.rightColumn}>
          {/* Action Recommendations */}
          <div className="glass-card" style={styles.recommendationsCard}>
            <h3 style={styles.curriculumTitle}>
              <FileText size={18} color="#8b5cf6" /> Actionable Resume Optimizations
            </h3>
            <p style={styles.curriculumSubtitle}>Implement these high-impact edits to maximize your interview callback rate.</p>
            
            <div style={styles.recList}>
              {recommendations.map((rec: string, idx: number) => (
                <div key={idx} style={styles.recRow}>
                  <span style={styles.recNumber}>0{idx + 1}</span>
                  <p style={styles.recText}>{rec}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Keyword Density */}
          <div className="glass-card" style={styles.keywordsCard}>
            <h3 style={styles.blockTitle}>
              <Info size={16} color="#0ea5e9" /> Key Term Density & Missing Keywords
            </h3>
            <p style={styles.blockSubtitle}>Comparison of vital skill keywords found in your CV vs. what the job requires.</p>
            
            <div style={styles.keywordsContent}>
              {/* Density Bars */}
              <div style={styles.densitySection}>
                <span style={styles.sectionLabel}>Found Keyword Density (%):</span>
                <div style={styles.barsList}>
                  {Object.entries(keywords).map(([word, density]: any) => (
                    <div key={word} style={styles.barRow}>
                      <span style={styles.barWord}>{word}</span>
                      <div style={styles.barContainer}>
                        <div style={styles.barBg}>
                          <div style={{ ...styles.barFill, width: `${Math.min(100, density * 18)}%` }} />
                        </div>
                        <span style={styles.barPercent}>{density}%</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Missing Keywords */}
              {missing.length > 0 && (
                <div style={styles.missingSection}>
                  <span style={styles.sectionLabel}>Missing Keywords:</span>
                  <div style={styles.missingBadgeGrid}>
                    {missing.map((word: string, idx: number) => (
                      <span key={idx} style={styles.missingBadge}>{word}</span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  loadingContainer: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    height: '60vh',
  },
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
  grid: {
    display: 'grid',
    gridTemplateColumns: '1fr 1.2fr',
    gap: '2rem',
    alignItems: 'stretch',
  },
  leftColumn: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1.25rem',
  },
  scoreCard: {
    display: 'flex',
    alignItems: 'center',
    gap: '2rem',
    padding: '2rem',
  },
  scoreTextContainer: {
    flex: 1,
  },
  scoreGradeText: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.4rem',
    fontWeight: 700,
    color: '#ffffff',
  },
  scoreDescription: {
    fontSize: '0.85rem',
    color: '#94a3b8',
    lineHeight: 1.45,
    marginTop: '0.5rem',
  },
  formattingCard: {
    padding: '1.5rem',
  },
  blockTitle: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.5rem',
    fontSize: '1.05rem',
    fontWeight: 700,
  },
  blockSubtitle: {
    fontSize: '0.8rem',
    color: '#475569',
    marginTop: '0.2rem',
    marginBottom: '1.25rem',
  },
  formattingList: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1rem',
  },
  formattingRow: {
    display: 'flex',
    alignItems: 'flex-start',
    gap: '0.75rem',
  },
  bulletPoint: {
    width: '6px',
    height: '6px',
    borderRadius: '9999px',
    background: '#ef4444',
    marginTop: '6px',
    boxShadow: '0 0 6px #ef4444',
  },
  formattingText: {
    fontSize: '0.85rem',
    color: '#cbd5e1',
    lineHeight: 1.4,
  },
  successRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.65rem',
    background: 'rgba(16, 185, 129, 0.05)',
    padding: '0.85rem',
    borderRadius: '8px',
    border: '1px solid rgba(16, 185, 129, 0.12)',
  },
  rightColumn: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1.25rem',
  },
  recommendationsCard: {
    padding: '1.75rem',
  },
  curriculumTitle: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.65rem',
    fontSize: '1.2rem',
    fontWeight: 700,
    fontFamily: "'Outfit', sans-serif",
  },
  curriculumSubtitle: {
    fontSize: '0.8rem',
    color: '#64748b',
    marginTop: '0.25rem',
    marginBottom: '1.5rem',
  },
  recList: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1.25rem',
  },
  recRow: {
    display: 'flex',
    alignItems: 'flex-start',
    gap: '1rem',
  },
  recNumber: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.1rem',
    fontWeight: 800,
    color: '#8b5cf6',
    background: 'rgba(139, 92, 246, 0.08)',
    border: '1px solid rgba(139, 92, 246, 0.15)',
    width: '32px',
    height: '32px',
    borderRadius: '6px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  recText: {
    flex: 1,
    fontSize: '0.85rem',
    color: '#cbd5e1',
    lineHeight: 1.45,
  },
  keywordsCard: {
    padding: '1.5rem',
  },
  keywordsContent: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1.5rem',
  },
  sectionLabel: {
    fontSize: '0.75rem',
    color: '#475569',
    fontWeight: 700,
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
    display: 'block',
    marginBottom: '0.65rem',
  },
  densitySection: {},
  barsList: {
    display: 'flex',
    flexDirection: 'column',
    gap: '0.75rem',
  },
  barRow: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: '1rem',
  },
  barWord: {
    fontSize: '0.8rem',
    fontWeight: 600,
    color: '#94a3b8',
    width: '130px',
  },
  barContainer: {
    flex: 1,
    display: 'flex',
    alignItems: 'center',
    gap: '0.75rem',
  },
  barBg: {
    flex: 1,
    height: '5px',
    background: 'rgba(255, 255, 255, 0.04)',
    borderRadius: '9999px',
    overflow: 'hidden',
  },
  barFill: {
    height: '100%',
    background: 'linear-gradient(90deg, #0ea5e9 0%, #8b5cf6 100%)',
    borderRadius: '9999px',
  },
  barPercent: {
    fontSize: '0.8rem',
    fontWeight: 700,
    color: '#cbd5e1',
    width: '32px',
    textAlign: 'right',
  },
  missingSection: {},
  missingBadgeGrid: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '0.4rem',
  },
  missingBadge: {
    background: 'rgba(239, 68, 68, 0.08)',
    color: '#fca5a5',
    border: '1px solid rgba(239, 68, 68, 0.15)',
    fontSize: '0.75rem',
    fontWeight: 600,
    padding: '0.25rem 0.6rem',
    borderRadius: '6px',
  }
};
