import React from 'react';
import { User, MapPin, Sparkles } from 'lucide-react';
import { CandidateProfile } from '../types';

interface HeaderProps {
  profile?: CandidateProfile | null;
}

export const Header: React.FC<HeaderProps> = ({ profile }) => {
  return (
    <header style={styles.header}>
      <div style={styles.left}>
        <div style={styles.avatarContainer}>
          <User size={20} color="#a855f7" />
        </div>
        <div>
          <div style={styles.welcomeRow}>
            <h1 style={styles.title}>{profile ? profile.name : "Guest Candidate"}</h1>
            <span style={styles.badge}>
              <Sparkles size={12} style={{ color: '#10b981' }} />
              ATS Profile Active
            </span>
          </div>
          <p style={styles.subtitle}>
            {profile ? profile.current_title : "No resume uploaded yet"}
          </p>
        </div>
      </div>

      <div style={styles.right}>
        {profile && profile.location && (
          <div style={styles.statBlock}>
            <MapPin size={14} color="#94a3b8" />
            <span style={styles.statText}>{profile.location}</span>
          </div>
        )}
      </div>
    </header>
  );
};

const styles: Record<string, React.CSSProperties> = {
  header: {
    height: '80px',
    background: 'rgba(9, 13, 22, 0.4)',
    backdropFilter: 'blur(10px)',
    borderBottom: '1px solid rgba(255, 255, 255, 0.05)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    padding: '0 2.5rem',
    position: 'sticky',
    top: 0,
    zIndex: 90,
  },
  left: {
    display: 'flex',
    alignItems: 'center',
    gap: '1rem',
  },
  avatarContainer: {
    width: '44px',
    height: '44px',
    borderRadius: '12px',
    background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.15) 0%, rgba(168, 85, 247, 0.1) 100%)',
    border: '1px solid rgba(139, 92, 246, 0.25)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  welcomeRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.75rem',
  },
  title: {
    fontSize: '1.25rem',
    fontWeight: 700,
    color: '#ffffff',
  },
  badge: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: '0.35rem',
    background: 'rgba(16, 185, 129, 0.08)',
    color: '#34d399',
    border: '1px solid rgba(16, 185, 129, 0.2)',
    fontSize: '0.75rem',
    fontWeight: 600,
    padding: '0.2rem 0.6rem',
    borderRadius: '9999px',
    boxShadow: '0 0 10px rgba(16, 185, 129, 0.05)',
  },
  subtitle: {
    fontSize: '0.85rem',
    color: '#94a3b8',
    marginTop: '0.15rem',
    fontWeight: 500,
  },
  right: {
    display: 'flex',
    alignItems: 'center',
    gap: '1.5rem',
  },
  statBlock: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.4rem',
    background: 'rgba(255, 255, 255, 0.02)',
    border: '1px solid rgba(255, 255, 255, 0.05)',
    padding: '0.5rem 0.85rem',
    borderRadius: '8px',
  },
  statText: {
    fontSize: '0.8rem',
    color: '#cbd5e1',
    fontWeight: 600,
  },
};
