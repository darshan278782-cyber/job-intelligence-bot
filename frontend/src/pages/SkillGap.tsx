import React, { useEffect, useState } from 'react';
import { CheckCircle2, HelpCircle, AlertCircle, BookOpen, Clock, Lightbulb, RefreshCw, Star } from 'lucide-react';
import { api } from '../services/api';
import { CandidateProfile } from '../types';

interface SkillGapProps {
  profile: CandidateProfile | null;
  selectedJobId: number | null;
  selectedJobCompany: string;
  selectedJobTitle: string;
}

export const SkillGap: React.FC<SkillGapProps> = ({
  profile,
  selectedJobId,
  selectedJobCompany,
  selectedJobTitle
}) => {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchSkillGap = async () => {
      if (profile) {
        setLoading(true);
        try {
          // If a job is selected, run gap analysis against it, otherwise run a general analysis
          const analysis = await api.getSkillGap(profile.id, selectedJobId || undefined);
          setData(analysis);
        } catch (e) {
          console.error(e);
        } finally {
          setLoading(false);
        }
      }
    };
    fetchSkillGap();
  }, [profile, selectedJobId]);

  if (loading) {
    return (
      <div style={styles.loadingContainer}>
        <RefreshCw className="animate-spin" size={32} color="#8b5cf6" />
        <p style={{ marginTop: '1rem', color: '#64748b' }}>Running AI Skill Gap Analysis...</p>
      </div>
    );
  }

  const strongSkills = data?.strong_skills || [];
  const partialSkills = data?.partial_skills || [];
  const missingSkills = data?.missing_skills || [];
  const learningPath = data?.learning_path || [];

  // Calculate total study hours
  const totalHours = learningPath.reduce((acc: number, val: any) => acc + (val.estimated_hours || 0), 0);

  return (
    <div className="page-container">
      {/* Header Info */}
      <div style={styles.headerRow}>
        <div>
          <h2 style={styles.pageTitle} className="gradient-text-primary">Technical Skill Gap & Curriculum</h2>
          <p style={styles.pageSubtitle}>
            {selectedJobId 
              ? `Analyzing your portfolio gaps against: ${selectedJobTitle} at ${selectedJobCompany}` 
              : "Generic market gap analysis based on your current profile skills."}
          </p>
        </div>
        {totalHours > 0 && (
          <div style={styles.hoursCard} className="glass-card">
            <Clock size={16} color="#fbbf24" />
            <div>
              <span style={styles.hoursLabel}>Est. Study Time</span>
              <h4 style={styles.hoursValue}>{totalHours} Hours</h4>
            </div>
          </div>
        )}
      </div>

      <div style={styles.grid}>
        {/* Left Side: Skill Categorization */}
        <div style={styles.leftColumn}>
          {/* Strong Skills */}
          <div className="glass-card" style={styles.skillBlock}>
            <h3 style={{ ...styles.blockTitle, color: '#34d399' }}>
              <CheckCircle2 size={16} /> Strong Matches ({strongSkills.length})
            </h3>
            <p style={styles.blockSubtitle}>Required skills present in your resume profile.</p>
            <div style={styles.badgeGrid}>
              {strongSkills.map((s: string, idx: number) => (
                <div key={idx} style={{ ...styles.skillBadge, borderColor: 'rgba(16, 185, 129, 0.15)', background: 'rgba(16, 185, 129, 0.03)', color: '#a7f3d0' }}>
                  {s}
                </div>
              ))}
              {strongSkills.length === 0 && <span style={styles.emptyText}>None detected</span>}
            </div>
          </div>

          {/* Partial Skills */}
          <div className="glass-card" style={styles.skillBlock}>
            <h3 style={{ ...styles.blockTitle, color: '#fbbf24' }}>
              <HelpCircle size={16} /> Depth Needed ({partialSkills.length})
            </h3>
            <p style={styles.blockSubtitle}>Skills you have but require deeper enterprise expertise.</p>
            <div style={styles.badgeGrid}>
              {partialSkills.map((s: string, idx: number) => (
                <div key={idx} style={{ ...styles.skillBadge, borderColor: 'rgba(245, 158, 11, 0.15)', background: 'rgba(245, 158, 11, 0.03)', color: '#fde68a' }}>
                  {s}
                </div>
              ))}
              {partialSkills.length === 0 && <span style={styles.emptyText}>None detected</span>}
            </div>
          </div>

          {/* Missing Skills */}
          <div className="glass-card" style={styles.skillBlock}>
            <h3 style={{ ...styles.blockTitle, color: '#f87171' }}>
              <AlertCircle size={16} /> Deficiencies ({missingSkills.length})
            </h3>
            <p style={styles.blockSubtitle}>Critical skills required by the job that are missing in your CV.</p>
            <div style={styles.badgeGrid}>
              {missingSkills.map((s: string, idx: number) => (
                <div key={idx} style={{ ...styles.skillBadge, borderColor: 'rgba(239, 68, 68, 0.15)', background: 'rgba(239, 68, 68, 0.03)', color: '#fca5a5' }}>
                  {s}
                </div>
              ))}
              {missingSkills.length === 0 && <span style={styles.emptyText}>None detected</span>}
            </div>
          </div>
        </div>

        {/* Right Side: AI-Generated Learning Path */}
        <div style={styles.rightColumn}>
          <div className="glass-card" style={{ ...styles.curriculumCard, height: '100%' }}>
            <h3 style={styles.curriculumTitle}>
              <BookOpen size={20} color="#8b5cf6" /> Personalized Upskilling Roadmap
            </h3>
            <p style={styles.curriculumSubtitle}>AI-designed learning modules targeting your specific tech gaps.</p>

            <div style={styles.roadmapTimeline}>
              {learningPath.map((module: any, idx: number) => (
                <div key={idx} style={styles.timelineItem}>
                  <div style={styles.timelinePoint}>
                    <div style={styles.timelinePointInner} />
                  </div>
                  <div style={styles.timelineContent}>
                    <div style={styles.moduleHeader}>
                      <h4 style={styles.moduleTitle}>{module.skill}</h4>
                      <span style={styles.moduleHours}>
                        <Clock size={12} /> {module.estimated_hours} Hours
                      </span>
                    </div>

                    {/* Sub-topics list */}
                    <div style={styles.topicsBlock}>
                      <span style={styles.sectionLabel}>Key Focus Areas:</span>
                      <ul style={styles.topicsList}>
                        {module.topics.map((t: string, tIdx: number) => (
                          <li key={tIdx} style={styles.topicLi}>
                            <Star size={8} color="#a78bfa" /> {t}
                          </li>
                        ))}
                      </ul>
                    </div>

                    {/* Resources list */}
                    <div style={styles.resourcesBlock}>
                      <span style={styles.sectionLabel}>Recommended Resources:</span>
                      <div style={styles.resourcesList}>
                        {module.resources.map((res: string, rIdx: number) => (
                          <div key={rIdx} style={styles.resourceCard}>
                            <Lightbulb size={13} color="#fbbf24" />
                            <span style={styles.resourceText}>{res}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              ))}

              {learningPath.length === 0 && (
                <div style={styles.emptyState}>
                  <p style={{ color: '#64748b' }}>No learning path required. Your skills fully cover this job listing!</p>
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
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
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
  hoursCard: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.85rem',
    padding: '0.85rem 1.25rem',
  },
  hoursLabel: {
    fontSize: '0.7rem',
    color: '#64748b',
    fontWeight: 600,
    textTransform: 'uppercase',
  },
  hoursValue: {
    fontSize: '1.1rem',
    fontWeight: 800,
    color: '#fbbf24',
    fontFamily: "'Outfit', sans-serif",
    marginTop: '0.1rem',
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: '5fr 7fr',
    gap: '2rem',
    alignItems: 'stretch',
  },
  leftColumn: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1.25rem',
  },
  skillBlock: {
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
    marginBottom: '1rem',
  },
  badgeGrid: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '0.5rem',
  },
  skillBadge: {
    border: '1px solid var(--border-color)',
    borderRadius: '8px',
    padding: '0.45rem 0.75rem',
    fontSize: '0.85rem',
    fontWeight: 500,
  },
  emptyText: {
    fontSize: '0.85rem',
    color: '#334155',
    fontStyle: 'italic',
  },
  rightColumn: {
    display: 'flex',
    flexDirection: 'column',
  },
  curriculumCard: {
    padding: '1.75rem',
  },
  curriculumTitle: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.65rem',
    fontSize: '1.25rem',
    fontWeight: 700,
    fontFamily: "'Outfit', sans-serif",
  },
  curriculumSubtitle: {
    fontSize: '0.8rem',
    color: '#64748b',
    marginTop: '0.25rem',
    marginBottom: '2rem',
  },
  roadmapTimeline: {
    position: 'relative',
    paddingLeft: '1.5rem',
    borderLeft: '1px solid rgba(255, 255, 255, 0.03)',
  },
  timelineItem: {
    position: 'relative',
    marginBottom: '2rem',
  },
  timelinePoint: {
    position: 'absolute',
    left: '-1.85rem',
    top: '4px',
    width: '11px',
    height: '11px',
    borderRadius: '9999px',
    background: '#090d16',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  timelinePointInner: {
    width: '5px',
    height: '5px',
    borderRadius: '9999px',
    background: '#8b5cf6',
    boxShadow: '0 0 8px #8b5cf6',
  },
  timelineContent: {
    display: 'flex',
    flexDirection: 'column',
    gap: '0.85rem',
  },
  moduleHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  moduleTitle: {
    fontSize: '1rem',
    fontWeight: 700,
    color: '#ffffff',
  },
  moduleHours: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: '0.3rem',
    fontSize: '0.75rem',
    fontWeight: 600,
    color: '#fbbf24',
    background: 'rgba(245, 158, 11, 0.08)',
    border: '1px solid rgba(245, 158, 11, 0.15)',
    padding: '0.2rem 0.5rem',
    borderRadius: '4px',
  },
  sectionLabel: {
    fontSize: '0.75rem',
    color: '#475569',
    fontWeight: 600,
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
    display: 'block',
    marginBottom: '0.35rem',
  },
  topicsBlock: {},
  topicsList: {
    listStyle: 'none',
    display: 'flex',
    flexDirection: 'column',
    gap: '0.35rem',
  },
  topicLi: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.45rem',
    color: '#94a3b8',
    fontSize: '0.8rem',
    fontWeight: 500,
  },
  resourcesBlock: {},
  resourcesList: {
    display: 'grid',
    gridTemplateColumns: '1fr 1fr',
    gap: '0.5rem',
  },
  resourceCard: {
    background: 'rgba(255, 255, 255, 0.01)',
    border: '1px solid rgba(255, 255, 255, 0.03)',
    borderRadius: '6px',
    padding: '0.5rem 0.75rem',
    display: 'flex',
    alignItems: 'center',
    gap: '0.45rem',
  },
  resourceText: {
    fontSize: '0.75rem',
    color: '#cbd5e1',
    fontWeight: 500,
    whiteSpace: 'nowrap',
    overflow: 'hidden',
    textOverflow: 'ellipsis',
  },
  emptyState: {
    padding: '3rem 0',
    textAlign: 'center',
  }
};
