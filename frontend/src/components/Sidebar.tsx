import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  LayoutDashboard,
  Upload,
  Briefcase,
  Bookmark,
  TrendingUp,
  Award,
  HelpCircle,
  FileText,
  History,
  Settings as SettingsIcon,
  Cpu
} from 'lucide-react';

interface SidebarProps {
  className?: string;
}

export const Sidebar: React.FC<SidebarProps> = () => {
  const location = useLocation();
  const currentPath = location.pathname;

  const menuItems = [
    { name: 'Dashboard', path: '/', icon: LayoutDashboard },
    { name: 'Upload Resume', path: '/upload', icon: Upload },
    { name: 'Job Matches', path: '/matches', icon: Briefcase },
    { name: 'Saved Jobs', path: '/saved', icon: Bookmark },
    { name: 'Skill Gap Analysis', path: '/skill-gap', icon: TrendingUp },
    { name: 'ATS Score', path: '/ats-score', icon: Award },
    { name: 'Interview Prep', path: '/interview', icon: HelpCircle },
    { name: 'Cover Letter Gen', path: '/cover-letter', icon: FileText },
    { name: 'Search History', path: '/history', icon: History },
    { name: 'Profile Settings', path: '/settings', icon: SettingsIcon },
  ];

  return (
    <aside style={styles.sidebar}>
      {/* Brand logo */}
      <div style={styles.brandContainer}>
        <div style={styles.brandIcon}>
          <Cpu size={20} color="#8b5cf6" />
        </div>
        <span style={styles.brandText}>JOB INTEL</span>
      </div>

      {/* Navigation Links */}
      <nav style={styles.nav}>
        {menuItems.map((item) => {
          const Icon = item.icon;
          const isActive = currentPath === item.path;
          return (
            <Link
              key={item.name}
              to={item.path}
              style={{
                ...styles.navLink,
                ...(isActive ? styles.activeNavLink : {}),
              }}
            >
              <Icon
                size={18}
                style={{
                  color: isActive ? '#ffffff' : '#94a3b8',
                  transition: 'color 0.2s ease',
                }}
              />
              <span>{item.name}</span>
              {isActive && <div style={styles.activeIndicator} />}
            </Link>
          );
        })}
      </nav>

      {/* Footer Info */}
      <div style={styles.footer}>
        <p style={styles.footerVersion}>v1.0.0 Production</p>
      </div>
    </aside>
  );
};

const styles: Record<string, React.CSSProperties> = {
  sidebar: {
    width: '260px',
    height: '100vh',
    position: 'fixed',
    top: 0,
    left: 0,
    background: 'rgba(11, 15, 25, 0.7)',
    backdropFilter: 'blur(20px)',
    borderRight: '1px solid rgba(255, 255, 255, 0.05)',
    display: 'flex',
    flexDirection: 'column',
    padding: '2rem 1rem',
    zIndex: 100,
  },
  brandContainer: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.75rem',
    paddingLeft: '0.75rem',
    marginBottom: '2.5rem',
  },
  brandIcon: {
    width: '36px',
    height: '36px',
    borderRadius: '10px',
    background: 'rgba(139, 92, 246, 0.15)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    border: '1px solid rgba(139, 92, 246, 0.25)',
  },
  brandText: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.2rem',
    fontWeight: 800,
    letterSpacing: '0.05em',
    background: 'linear-gradient(135deg, #ffffff 30%, #8b5cf6 100%)',
    WebkitBackgroundClip: 'text',
    WebkitTextFillColor: 'transparent',
  },
  nav: {
    display: 'flex',
    flexDirection: 'column',
    gap: '0.5rem',
    flex: 1,
  },
  navLink: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.75rem',
    padding: '0.8rem 1rem',
    borderRadius: '10px',
    color: '#94a3b8',
    textDecoration: 'none',
    fontSize: '0.9rem',
    fontWeight: 500,
    transition: 'all 0.2s cubic-bezier(0.4, 0, 0.2, 1)',
    position: 'relative',
  },
  activeNavLink: {
    background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.15) 0%, rgba(139, 92, 246, 0.05) 100%)',
    color: '#ffffff',
    fontWeight: 600,
    border: '1px solid rgba(139, 92, 246, 0.2)',
  },
  activeIndicator: {
    position: 'absolute',
    left: 0,
    top: '25%',
    height: '50%',
    width: '4px',
    background: '#8b5cf6',
    borderRadius: '0 4px 4px 0',
    boxShadow: '0 0 10px #8b5cf6',
  },
  footer: {
    marginTop: 'auto',
    paddingLeft: '0.75rem',
  },
  footerVersion: {
    fontSize: '0.75rem',
    color: '#475569',
    fontWeight: 500,
  },
};
