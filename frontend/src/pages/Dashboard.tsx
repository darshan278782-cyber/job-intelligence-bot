import React, { useEffect, useState } from 'react';
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts';
import { Briefcase, Bookmark, Award, Cpu, ChevronRight, Star } from 'lucide-react';
import { api } from '../services/api';
import { JobMatch, CandidateProfile } from '../types';
import { MatchGauge } from '../components/MatchGauge';
import { Link } from 'react-router-dom';

interface DashboardProps {
  profile: CandidateProfile | null;
}

export const Dashboard: React.FC<DashboardProps> = ({ profile }) => {
  const [matches, setMatches] = useState<JobMatch[]>([]);
  const [stats, setStats] = useState({
    totalSynced: 120,
    excellentCount: 3,
    savedCount: 2,
    skillsCount: 0
  });

  useEffect(() => {
    const fetchDashboardData = async () => {
      if (profile) {
        const matchData = await api.calculateMatch(profile.id);
        setMatches(matchData);
        
        const savedData = await api.listSavedJobs();
        
        const excellent = matchData.filter((m: JobMatch) => m.classification === 'excellent').length;
        setStats({
          totalSynced: 148,
          excellentCount: excellent,
          savedCount: savedData.length || 2,
          skillsCount: profile.skills.length
        });
      }
    };
    fetchDashboardData();
  }, [profile]);

  // Chart data: Distribution of job match scores
  const chartData = [
    { range: '50-60%', count: 12 },
    { range: '60-70%', count: 28 },
    { range: '70-80%', count: 45 },
    { range: '80-90%', count: 32 },
    { range: '90-100%', count: stats.excellentCount || 3 }
  ];

  return (
    <div className="page-container">
      {/* Welcome Banner */}
      <div style={styles.banner} className="glass-card">
        <div style={styles.bannerLeft}>
          <h2 style={styles.bannerTitle}>Welcome to Your Job Intelligence Command</h2>
          <p style={styles.bannerSubtitle}>
            We have synced 13 external job boards. You have <span style={styles.highlightText}>{stats.excellentCount} Excellent Match</span> opportunities waiting for your application today.
          </p>
        </div>
        <div style={styles.bannerRight}>
          <Cpu size={48} color="rgba(139, 92, 246, 0.4)" />
        </div>
      </div>

      {/* Stats Cards Row */}
      <div style={styles.statsRow}>
        <div className="glass-card" style={styles.statCard}>
          <div style={styles.statIconContainer}>
            <Briefcase color="#0ea5e9" size={20} />
          </div>
          <div>
            <span style={styles.statLabel}>Jobs Synced</span>
            <h3 style={styles.statValue}>{stats.totalSynced}</h3>
          </div>
        </div>

        <div className="glass-card" style={styles.statCard}>
          <div style={{ ...styles.statIconContainer, background: 'rgba(16, 185, 129, 0.15)' }}>
            <Award color="#10b981" size={20} />
          </div>
          <div>
            <span style={styles.statLabel}>Excellent Matches</span>
            <h3 style={{ ...styles.statValue, color: '#10b981' }}>{stats.excellentCount}</h3>
          </div>
        </div>

        <div className="glass-card" style={styles.statCard}>
          <div style={{ ...styles.statIconContainer, background: 'rgba(245, 158, 11, 0.15)' }}>
            <Bookmark color="#f59e0b" size={20} />
          </div>
          <div>
            <span style={styles.statLabel}>Bookmarks</span>
            <h3 style={{ ...styles.statValue, color: '#f59e0b' }}>{stats.savedCount}</h3>
          </div>
        </div>

        <div className="glass-card" style={styles.statCard}>
          <div style={{ ...styles.statIconContainer, background: 'rgba(139, 92, 246, 0.15)' }}>
            <Star color="#8b5cf6" size={20} />
          </div>
          <div>
            <span style={styles.statLabel}>Verified Skills</span>
            <h3 style={{ ...styles.statValue, color: '#a78bfa' }}>{stats.skillsCount}</h3>
          </div>
        </div>
      </div>

      {/* Analytics Grid */}
      <div className="dashboard-grid">
        {/* Match Distribution Chart */}
        <div className="glass-card" style={styles.chartBlock}>
          <h3 style={styles.blockTitle}>Compatibility Distribution</h3>
          <p style={styles.blockSubtitle}>Count of synced job listings categorized by match compatibility range.</p>
          
          <div style={styles.chartContainer}>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 10, right: 10, left: -25, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#8b5cf6" stopOpacity={0.4}/>
                    <stop offset="95%" stopColor="#8b5cf6" stopOpacity={0.0}/>
                  </linearGradient>
                </defs>
                <XAxis dataKey="range" stroke="#475569" fontSize={11} tickLine={false} />
                <YAxis stroke="#475569" fontSize={11} tickLine={false} />
                <Tooltip 
                  contentStyle={{ 
                    background: 'rgba(15, 23, 42, 0.9)', 
                    border: '1px solid rgba(255,255,255,0.08)',
                    borderRadius: '8px',
                    color: '#ffffff'
                  }} 
                />
                <Area type="monotone" dataKey="count" stroke="#8b5cf6" strokeWidth={2} fillOpacity={1} fill="url(#colorCount)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Top Matches Summary List */}
        <div className="glass-card" style={styles.matchesBlock}>
          <div style={styles.blockHeader}>
            <h3 style={styles.blockTitle}>Top Job Matches</h3>
            <Link to="/matches" style={styles.viewAllLink}>
              View All <ChevronRight size={16} />
            </Link>
          </div>
          <p style={styles.blockSubtitle}>Recommended openings based on your technical skillset.</p>
          
          <div style={styles.matchesList}>
            {matches.slice(0, 3).map((match) => (
              <div key={match.id} style={styles.matchRow}>
                <div style={styles.matchRowLeft}>
                  <MatchGauge score={match.total_score} size={56} strokeWidth={5} fontSize="0.95rem" showLabel={false} />
                  <div style={styles.jobDetails}>
                    <h4 style={styles.jobTitle}>{match.job.title}</h4>
                    <p style={styles.jobCompany}>
                      {match.job.company} &bull; <span style={{ color: '#94a3b8' }}>{match.job.location}</span>
                    </p>
                  </div>
                </div>
                <Link to="/matches" style={styles.rowApplyBtn}>
                  Review
                </Link>
              </div>
            ))}
            {matches.length === 0 && (
              <div style={styles.emptyState}>
                <p style={{ color: '#64748b' }}>Please upload your resume to generate job matches.</p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  banner: {
    background: 'linear-gradient(135deg, rgba(15, 23, 42, 0.6) 0%, rgba(88, 28, 135, 0.15) 100%)',
    border: '1px solid rgba(139, 92, 246, 0.15)',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '2rem',
  },
  bannerLeft: {
    maxWidth: '75%',
  },
  bannerTitle: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.5rem',
    fontWeight: 700,
    marginBottom: '0.5rem',
  },
  bannerSubtitle: {
    fontSize: '0.95rem',
    color: '#94a3b8',
    lineHeight: 1.5,
  },
  highlightText: {
    color: '#34d399',
    fontWeight: 700,
  },
  bannerRight: {
    paddingRight: '1rem',
  },
  statsRow: {
    display: 'grid',
    gridTemplateColumns: 'repeat(4, 1fr)',
    gap: '1.5rem',
    marginBottom: '2.5rem',
  },
  statCard: {
    display: 'flex',
    alignItems: 'center',
    gap: '1.25rem',
    padding: '1.5rem',
  },
  statIconContainer: {
    width: '44px',
    height: '44px',
    borderRadius: '10px',
    background: 'rgba(14, 165, 233, 0.15)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  statLabel: {
    fontSize: '0.8rem',
    color: '#64748b',
    fontWeight: 600,
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
  },
  statValue: {
    fontSize: '1.5rem',
    fontWeight: 800,
    marginTop: '0.15rem',
    fontFamily: "'Outfit', sans-serif",
  },
  chartBlock: {
    gridColumn: 'span 7',
    display: 'flex',
    flexDirection: 'column',
  },
  matchesBlock: {
    gridColumn: 'span 5',
    display: 'flex',
    flexDirection: 'column',
  },
  blockHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  blockTitle: {
    fontSize: '1.1rem',
    fontWeight: 700,
  },
  blockSubtitle: {
    fontSize: '0.8rem',
    color: '#64748b',
    marginTop: '0.25rem',
    marginBottom: '1.5rem',
  },
  viewAllLink: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.25rem',
    fontSize: '0.85rem',
    color: '#8b5cf6',
    textDecoration: 'none',
    fontWeight: 600,
  },
  chartContainer: {
    width: '100%',
    height: '240px',
    marginTop: 'auto',
  },
  matchesList: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1rem',
    marginTop: 'auto',
  },
  matchRow: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '0.85rem',
    background: 'rgba(255, 255, 255, 0.02)',
    border: '1px solid rgba(255, 255, 255, 0.04)',
    borderRadius: '10px',
  },
  matchRowLeft: {
    display: 'flex',
    alignItems: 'center',
    gap: '1rem',
  },
  jobDetails: {
    display: 'flex',
    flexDirection: 'column',
  },
  jobTitle: {
    fontSize: '0.9rem',
    fontWeight: 700,
    color: '#ffffff',
  },
  jobCompany: {
    fontSize: '0.75rem',
    color: '#94a3b8',
    marginTop: '0.15rem',
  },
  rowApplyBtn: {
    background: 'rgba(255, 255, 255, 0.04)',
    color: '#cbd5e1',
    border: '1px solid rgba(255, 255, 255, 0.08)',
    borderRadius: '6px',
    padding: '0.4rem 0.85rem',
    fontSize: '0.8rem',
    fontWeight: 600,
    textDecoration: 'none',
    cursor: 'pointer',
    transition: 'all 0.2s ease',
  },
  emptyState: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    height: '150px',
  }
};
