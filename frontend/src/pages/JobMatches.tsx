import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, MapPin, Briefcase, Bookmark, ExternalLink, Award, TrendingUp } from 'lucide-react';
import { api } from '../services/api';
import { JobMatch, CandidateProfile } from '../types';
import { MatchGauge } from '../components/MatchGauge';

interface JobMatchesProps {
  profile: CandidateProfile | null;
  onSelectJobForAnalysis: (jobId: number, company: string, title: string, desc: string) => void;
}

export const JobMatches: React.FC<JobMatchesProps> = ({ profile, onSelectJobForAnalysis }) => {
  const [matches, setMatches] = useState<JobMatch[]>([]);
  const [filteredMatches, setFilteredMatches] = useState<JobMatch[]>([]);
  
  // Filters
  const [search, setSearch] = useState('');
  const [workMode, setWorkMode] = useState('all');
  const [source, setSource] = useState('all');
  
  const navigate = useNavigate();

  useEffect(() => {
    const fetchMatches = async () => {
      if (profile) {
        const data = await api.calculateMatch(profile.id);
        setMatches(data);
        setFilteredMatches(data);
      }
    };
    fetchMatches();
  }, [profile]);

  useEffect(() => {
    let result = matches;

    // Apply Search
    if (search.trim()) {
      const q = search.toLowerCase();
      result = result.filter(
        m => m.job.title.toLowerCase().includes(q) || m.job.company.toLowerCase().includes(q)
      );
    }

    // Apply Work Mode Filter
    if (workMode !== 'all') {
      result = result.filter(m => m.job.work_mode === workMode);
    }

    // Apply Source Filter
    if (source !== 'all') {
      result = result.filter(m => m.job.source_name?.toLowerCase() === source.toLowerCase());
    }

    setFilteredMatches(result);
  }, [search, workMode, source, matches]);

  const handleSaveJob = async (jobId: number) => {
    try {
      await api.saveJob(jobId, "Saved from dashboard matches");
      alert("Job bookmarked successfully!");
    } catch (e) {
      console.error(e);
    }
  };

  const triggerAtsScore = (m: JobMatch) => {
    onSelectJobForAnalysis(m.job.id, m.job.company, m.job.title, m.job.description || "");
    navigate('/ats-score');
  };

  const triggerSkillGap = (m: JobMatch) => {
    onSelectJobForAnalysis(m.job.id, m.job.company, m.job.title, m.job.description || "");
    navigate('/skill-gap');
  };

  const getSourceBadgeStyle = (sourceName?: string) => {
    const name = (sourceName || 'public').toLowerCase();
    if (name === 'jsearch') return { ...styles.sourceBadge, background: 'rgba(14, 165, 233, 0.12)', color: '#38bdf8' };
    if (name === 'adzuna') return { ...styles.sourceBadge, background: 'rgba(139, 92, 246, 0.12)', color: '#a78bfa' };
    if (name === 'usajobs') return { ...styles.sourceBadge, background: 'rgba(245, 158, 11, 0.12)', color: '#fbbf24' };
    return { ...styles.sourceBadge, background: 'rgba(255,255,255,0.04)', color: '#94a3b8' };
  };

  return (
    <div className="page-container">
      <h2 style={styles.pageTitle} className="gradient-text-primary">Synced Job Compatibility Matches</h2>
      <p style={styles.pageSubtitle}>Explore aggregated openings from 13 sources scored and ranked against your profile.</p>

      {/* Filters Card */}
      <div className="glass-card" style={styles.filtersCard}>
        <div style={styles.filterGroup}>
          <div style={styles.searchWrapper}>
            <Search size={18} color="#475569" style={styles.searchIcon} />
            <input 
              type="text" 
              placeholder="Search by title or company..." 
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              style={styles.searchInput}
            />
          </div>
        </div>

        <div style={styles.selectGroup}>
          <select 
            value={workMode} 
            onChange={(e) => setWorkMode(e.target.value)} 
            style={styles.selectInput}
          >
            <option value="all">All Work Modes</option>
            <option value="remote">Remote</option>
            <option value="hybrid">Hybrid</option>
            <option value="onsite">Onsite</option>
          </select>

          <select 
            value={source} 
            onChange={(e) => setSource(e.target.value)} 
            style={styles.selectInput}
          >
            <option value="all">All Sources</option>
            <option value="jsearch">JSearch</option>
            <option value="adzuna">Adzuna</option>
            <option value="usajobs">USAJobs</option>
            <option value="greenhouse">Greenhouse</option>
            <option value="lever">Lever</option>
            <option value="wellfound">Wellfound</option>
            <option value="instahyre">Instahyre</option>
          </select>
        </div>
      </div>

      {/* Matches List */}
      <div style={styles.listContainer}>
        {filteredMatches.map((m) => (
          <div key={m.id} className="glass-card" style={styles.matchCard}>
            {/* Left: Gauge and Job Basic Info */}
            <div style={styles.cardLeft}>
              <MatchGauge score={m.total_score} size={88} strokeWidth={6} fontSize="1.3rem" />
              
              <div style={styles.jobInfo}>
                <div style={styles.titleRow}>
                  <h3 style={styles.jobTitle}>{m.job.title}</h3>
                  <span style={getSourceBadgeStyle(m.job.source_name)}>{m.job.source_name || 'Public Board'}</span>
                </div>
                <p style={styles.jobCompany}>{m.job.company}</p>
                
                <div style={styles.metaRow}>
                  <div style={styles.metaItem}>
                    <MapPin size={14} color="#475569" />
                    <span>{m.job.location || 'Not specified'}</span>
                  </div>
                  <div style={styles.metaItem}>
                    <Briefcase size={14} color="#475569" />
                    <span>{(m.job.work_mode || 'onsite').toUpperCase()}</span>
                  </div>
                  {m.job.salary_display && (
                    <div style={styles.metaItem}>
                      <span style={styles.salaryLabel}>💰</span>
                      <span style={styles.salaryText}>{m.job.salary_display}</span>
                    </div>
                  )}
                </div>

                {m.matched_skills && m.matched_skills.length > 0 && (
                  <div style={styles.skillsRow}>
                    <span style={styles.skillsLabel}>Matched:</span>
                    {m.matched_skills.slice(0, 4).map((s, idx) => (
                      <span key={idx} style={styles.skillBadge}>{s}</span>
                    ))}
                    {m.matched_skills.length > 4 && (
                      <span style={{ ...styles.skillBadge, background: 'transparent', border: 'none' }}>
                        +{m.matched_skills.length - 4} more
                      </span>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* Right: Scoring Details & Action Buttons */}
            <div style={styles.cardRight}>
              {/* Micro-scores */}
              <div style={styles.scoresGrid}>
                <div style={styles.scoreItem}>
                  <span style={styles.scoreLabel}>Skills</span>
                  <span style={{ ...styles.scoreVal, color: '#10b981' }}>{m.skills_score}%</span>
                </div>
                <div style={styles.scoreItem}>
                  <span style={styles.scoreLabel}>Experience</span>
                  <span style={{ ...styles.scoreVal, color: '#0ea5e9' }}>{m.experience_score}%</span>
                </div>
                <div style={styles.scoreItem}>
                  <span style={styles.scoreLabel}>Title</span>
                  <span style={{ ...styles.scoreVal, color: '#a855f7' }}>{m.title_score}%</span>
                </div>
              </div>

              {/* Actions */}
              <div style={styles.actionsColumn}>
                <div style={styles.actionRow}>
                  <button 
                    style={styles.iconBtn} 
                    title="Bookmark Job"
                    onClick={() => handleSaveJob(m.job.id)}
                  >
                    <Bookmark size={16} />
                  </button>
                  <a 
                    href={m.job.apply_url} 
                    target="_blank" 
                    rel="noreferrer"
                    style={styles.applyBtn}
                  >
                    Apply <ExternalLink size={14} />
                  </a>
                </div>
                <div style={styles.actionRow}>
                  <button 
                    style={styles.aiBtn} 
                    onClick={() => triggerAtsScore(m)}
                    title="Run ATS Analysis"
                  >
                    <Award size={13} /> ATS Score
                  </button>
                  <button 
                    style={{ ...styles.aiBtn, borderColor: 'rgba(14, 165, 233, 0.2)', color: '#38bdf8' }} 
                    onClick={() => triggerSkillGap(m)}
                    title="Analyze Skill Gap"
                  >
                    <TrendingUp size={13} /> Skill Gap
                  </button>
                </div>
              </div>
            </div>
          </div>
        ))}

        {filteredMatches.length === 0 && (
          <div style={styles.emptyState}>
            <p style={{ color: '#64748b' }}>No jobs match your search filters.</p>
          </div>
        )}
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  pageTitle: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.75rem',
    fontWeight: 800,
  },
  pageSubtitle: {
    fontSize: '0.9rem',
    color: '#64748b',
    marginTop: '0.25rem',
    marginBottom: '2rem',
  },
  filtersCard: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: '1.5rem',
    padding: '1.25rem 1.5rem',
    marginBottom: '2rem',
  },
  filterGroup: {
    flex: 1,
  },
  searchWrapper: {
    position: 'relative',
    width: '100%',
  },
  searchIcon: {
    position: 'absolute',
    left: '12px',
    top: '50%',
    transform: 'translateY(-50%)',
  },
  searchInput: {
    width: '100%',
    background: 'rgba(255, 255, 255, 0.02)',
    border: '1px solid rgba(255, 255, 255, 0.06)',
    borderRadius: '8px',
    padding: '0.65rem 1rem 0.65rem 2.5rem',
    color: '#ffffff',
    fontFamily: 'var(--font-body)',
    fontSize: '0.9rem',
    outline: 'none',
    transition: 'all 0.2s ease',
  },
  selectGroup: {
    display: 'flex',
    gap: '0.75rem',
  },
  selectInput: {
    background: 'rgba(255, 255, 255, 0.03)',
    border: '1px solid rgba(255, 255, 255, 0.06)',
    borderRadius: '8px',
    padding: '0.65rem 1rem',
    color: '#cbd5e1',
    fontFamily: 'var(--font-body)',
    fontSize: '0.85rem',
    outline: 'none',
    cursor: 'pointer',
  },
  listContainer: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1.25rem',
  },
  matchCard: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '1.5rem',
  },
  cardLeft: {
    display: 'flex',
    alignItems: 'center',
    gap: '1.5rem',
    flex: 1,
  },
  jobInfo: {
    display: 'flex',
    flexDirection: 'column',
  },
  titleRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.75rem',
  },
  jobTitle: {
    fontSize: '1.1rem',
    fontWeight: 700,
    color: '#ffffff',
  },
  sourceBadge: {
    fontSize: '0.7rem',
    fontWeight: 700,
    padding: '0.15rem 0.5rem',
    borderRadius: '4px',
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
  },
  jobCompany: {
    fontSize: '0.9rem',
    color: '#8b5cf6',
    fontWeight: 600,
    marginTop: '0.2rem',
  },
  metaRow: {
    display: 'flex',
    gap: '1.25rem',
    marginTop: '0.65rem',
  },
  metaItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.35rem',
    fontSize: '0.8rem',
    color: '#94a3b8',
    fontWeight: 500,
  },
  salaryLabel: {
    fontSize: '0.9rem',
  },
  salaryText: {
    color: '#fbbf24',
    fontWeight: 600,
  },
  skillsRow: {
    display: 'flex',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '0.4rem',
    marginTop: '0.85rem',
  },
  skillsLabel: {
    fontSize: '0.75rem',
    color: '#475569',
    fontWeight: 700,
    textTransform: 'uppercase',
    marginRight: '0.2rem',
  },
  skillBadge: {
    background: 'rgba(255, 255, 255, 0.02)',
    border: '1px solid rgba(255, 255, 255, 0.05)',
    borderRadius: '6px',
    padding: '0.25rem 0.6rem',
    fontSize: '0.75rem',
    color: '#94a3b8',
    fontWeight: 500,
  },
  cardRight: {
    display: 'flex',
    alignItems: 'center',
    gap: '2.5rem',
  },
  scoresGrid: {
    display: 'flex',
    gap: '1.25rem',
    background: 'rgba(255, 255, 255, 0.01)',
    border: '1px solid rgba(255, 255, 255, 0.03)',
    padding: '0.85rem 1.25rem',
    borderRadius: '10px',
  },
  scoreItem: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '0.25rem',
  },
  scoreLabel: {
    fontSize: '0.7rem',
    color: '#475569',
    fontWeight: 700,
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
  },
  scoreVal: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1rem',
    fontWeight: 700,
  },
  actionsColumn: {
    display: 'flex',
    flexDirection: 'column',
    gap: '0.5rem',
  },
  actionRow: {
    display: 'flex',
    gap: '0.5rem',
  },
  iconBtn: {
    background: 'rgba(255, 255, 255, 0.03)',
    color: '#94a3b8',
    border: '1px solid rgba(255, 255, 255, 0.05)',
    borderRadius: '8px',
    width: '36px',
    height: '36px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    cursor: 'pointer',
    transition: 'all 0.2s ease',
  },
  applyBtn: {
    background: 'linear-gradient(135deg, #0d9488 0%, #0f766e 100%)',
    color: '#ffffff',
    border: 'none',
    borderRadius: '8px',
    padding: '0.5rem 1rem',
    fontSize: '0.85rem',
    fontWeight: 600,
    textDecoration: 'none',
    display: 'inline-flex',
    alignItems: 'center',
    gap: '0.4rem',
    cursor: 'pointer',
    height: '36px',
    transition: 'all 0.2s ease',
  },
  aiBtn: {
    background: 'transparent',
    border: '1px solid rgba(139, 92, 246, 0.2)',
    color: '#a78bfa',
    borderRadius: '6px',
    padding: '0.35rem 0.65rem',
    fontSize: '0.75rem',
    fontWeight: 600,
    cursor: 'pointer',
    display: 'flex',
    alignItems: 'center',
    gap: '0.3rem',
    flex: 1,
    justifyContent: 'center',
    transition: 'all 0.2s ease',
  },
  emptyState: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    height: '200px',
  }
};
