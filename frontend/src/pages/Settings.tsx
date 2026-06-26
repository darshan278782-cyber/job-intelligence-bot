import React, { useState, useEffect } from 'react';
import { Settings as SettingsIcon, User, Mail, MapPin, DollarSign, Award, Save, RefreshCw, CheckCircle, Briefcase, Plus, X } from 'lucide-react';
import { api } from '../services/api';
import { CandidateProfile, Skill } from '../types';

interface SettingsProps {
  profile: CandidateProfile | null;
  onProfileUpdated: (updatedProfile: CandidateProfile) => void;
}

export const Settings: React.FC<SettingsProps> = ({ profile, onProfileUpdated }) => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [phone, setPhone] = useState('');
  const [location, setLocation] = useState('');
  const [currentTitle, setCurrentTitle] = useState('');
  const [salaryExpectation, setSalaryExpectation] = useState<number>(0);
  const [summary, setSummary] = useState('');
  const [skills, setSkills] = useState<Skill[]>([]);
  const [newSkillName, setNewSkillName] = useState('');
  const [newSkillCategory, setNewSkillCategory] = useState('tool');
  
  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);

  useEffect(() => {
    if (profile) {
      setName(profile.name || '');
      setEmail(profile.email || '');
      setPhone(profile.phone || '');
      setLocation(profile.location || '');
      setCurrentTitle(profile.current_title || '');
      setSalaryExpectation(profile.salary_expectation || 0);
      setSummary(profile.summary || '');
      setSkills(profile.skills || []);
    }
  }, [profile]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    setSaving(true);
    setSaveSuccess(false);

    try {
      // Simulate API call delay
      await new Promise((resolve) => setTimeout(resolve, 800));

      const updatedProfile: CandidateProfile = {
        ...profile,
        name,
        email,
        phone,
        location,
        current_title: currentTitle,
        salary_expectation: salaryExpectation,
        summary,
        skills
      };

      onProfileUpdated(updatedProfile);
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (err) {
      console.error("Error updating profile", err);
    } finally {
      setSaving(false);
    }
  };

  const handleAddSkill = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSkillName.trim()) return;

    // Check if skill already exists
    if (skills.some(s => s.name.toLowerCase() === newSkillName.trim().toLowerCase())) {
      setNewSkillName('');
      return;
    }

    const newSkill: Skill = {
      name: newSkillName.trim(),
      category: newSkillCategory,
      is_inferred: false,
      confidence_score: 1.0
    };

    setSkills([...skills, newSkill]);
    setNewSkillName('');
  };

  const handleRemoveSkill = (skillName: string) => {
    setSkills(skills.filter(s => s.name !== skillName));
  };

  if (!profile) {
    return (
      <div className="page-container">
        <div style={styles.emptyContainer} className="glass-card">
          <User size={48} color="#64748b" style={{ marginBottom: '1.5rem' }} />
          <h3 style={{ fontFamily: "'Outfit', sans-serif", fontSize: '1.25rem', color: '#ffffff' }}>No Profile Loaded</h3>
          <p style={{ color: '#64748b', fontSize: '0.85rem', marginTop: '0.5rem', textAlign: 'center', maxWidth: '360px' }}>
            Please upload a resume first to extract your baseline profile details before customizing your career parameters.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container">
      {/* Header */}
      <div style={styles.headerRow}>
        <h2 style={styles.pageTitle} className="gradient-text-primary">Profile & Career Settings</h2>
        <p style={styles.pageSubtitle}>
          Review and update your core credentials, contact parameters, and custom skill matrices.
        </p>
      </div>

      <div style={styles.grid}>
        {/* Left Side: General Profile Form */}
        <div style={styles.leftColumn}>
          <form className="glass-card" style={styles.formCard} onSubmit={handleSave}>
            <div style={styles.cardHeader}>
              <User size={18} color="#8b5cf6" />
              <h3 style={styles.cardTitle}>General Information</h3>
            </div>
            
            <div className="form-group">
              <label>Full Name</label>
              <input 
                type="text" 
                className="form-input" 
                value={name} 
                onChange={(e) => setName(e.target.value)} 
                required 
              />
            </div>

            <div style={styles.row}>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Email Address</label>
                <input 
                  type="email" 
                  className="form-input" 
                  value={email} 
                  onChange={(e) => setEmail(e.target.value)} 
                  required 
                />
              </div>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Phone Number</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={phone} 
                  onChange={(e) => setPhone(e.target.value)} 
                />
              </div>
            </div>

            <div style={styles.row}>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Location</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={location} 
                  onChange={(e) => setLocation(e.target.value)} 
                />
              </div>
              <div className="form-group" style={{ flex: 1 }}>
                <label>Current/Target Job Title</label>
                <input 
                  type="text" 
                  className="form-input" 
                  value={currentTitle} 
                  onChange={(e) => setCurrentTitle(e.target.value)} 
                />
              </div>
            </div>

            <div className="form-group">
              <label>Annual Salary Expectation ($ USD)</label>
              <div style={styles.inputIconWrapper}>
                <DollarSign size={16} style={styles.inputIcon} />
                <input 
                  type="number" 
                  className="form-input" 
                  style={{ paddingLeft: '2.25rem' }}
                  value={salaryExpectation} 
                  onChange={(e) => setSalaryExpectation(parseInt(e.target.value, 10) || 0)} 
                />
              </div>
            </div>

            <div className="form-group">
              <label>Professional Profile Summary</label>
              <textarea 
                className="form-textarea" 
                value={summary} 
                onChange={(e) => setSummary(e.target.value)} 
                style={{ minHeight: '100px' }}
              />
            </div>

            <div style={styles.btnRow}>
              {saveSuccess && (
                <div style={styles.successMessage}>
                  <CheckCircle size={16} color="#10b981" />
                  <span>Profile updated successfully!</span>
                </div>
              )}
              <button 
                type="submit" 
                className="btn-primary" 
                disabled={saving}
                style={{ marginLeft: 'auto' }}
              >
                {saving ? <RefreshCw className="animate-spin" size={16} /> : <Save size={16} />}
                Save Profile Updates
              </button>
            </div>
          </form>
        </div>

        {/* Right Side: Skills Matrix Adjuster */}
        <div style={styles.rightColumn}>
          <div className="glass-card" style={styles.skillsCard}>
            <div style={styles.cardHeader}>
              <Award size={18} color="#0ea5e9" />
              <h3 style={styles.cardTitle}>Skills Matrix ({skills.length})</h3>
            </div>
            <p style={styles.cardSubtitle}>
              Directly edit your extracted & inferred skills. Adding skills will refine your job match recommendations.
            </p>

            {/* Add Skill Mini Form */}
            <div style={styles.addSkillRow}>
              <input 
                type="text" 
                className="form-input" 
                placeholder="e.g. AWS, React, CAD open API..."
                value={newSkillName}
                onChange={(e) => setNewSkillName(e.target.value)}
                style={{ flex: 2, height: '38px' }}
              />
              <select 
                className="form-select"
                value={newSkillCategory}
                onChange={(e) => setNewSkillCategory(e.target.value)}
                style={{ flex: 1, height: '38px', padding: '0 0.5rem' }}
              >
                <option value="programming_language">Language</option>
                <option value="framework">Framework</option>
                <option value="tool">Tool / Lib</option>
                <option value="domain">Domain / Concept</option>
                <option value="devops">DevOps</option>
              </select>
              <button 
                className="btn-primary" 
                onClick={handleAddSkill}
                style={{ height: '38px', padding: '0 1rem' }}
              >
                <Plus size={16} />
              </button>
            </div>

            <div style={styles.divider} />

            {/* Skill Badges List */}
            <div style={styles.skillsGrid}>
              {skills.map((skill, index) => (
                <div key={index} style={styles.skillBadge}>
                  <span>{skill.name}</span>
                  {skill.is_inferred && <span style={styles.inferredLabel}>inferred</span>}
                  <button 
                    style={styles.removeSkillBtn} 
                    onClick={() => handleRemoveSkill(skill.name)}
                    type="button"
                  >
                    <X size={12} />
                  </button>
                </div>
              ))}
              {skills.length === 0 && (
                <p style={{ color: '#475569', fontSize: '0.85rem', padding: '1rem 0' }}>No skills added yet.</p>
              )}
            </div>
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
    gridTemplateColumns: '1.3fr 1fr',
    gap: '2rem',
    alignItems: 'stretch',
  },
  leftColumn: {
    display: 'flex',
    flexDirection: 'column',
  },
  formCard: {
    padding: '1.75rem',
    display: 'flex',
    flexDirection: 'column',
    gap: '1rem',
  },
  cardHeader: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.65rem',
    marginBottom: '0.5rem',
  },
  cardTitle: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.15rem',
    fontWeight: 700,
    color: '#ffffff',
  },
  cardSubtitle: {
    fontSize: '0.8rem',
    color: '#64748b',
    marginTop: '-0.25rem',
    marginBottom: '1rem',
  },
  row: {
    display: 'flex',
    gap: '1rem',
  },
  inputIconWrapper: {
    position: 'relative',
    display: 'flex',
    alignItems: 'center',
  },
  inputIcon: {
    position: 'absolute',
    left: '0.75rem',
    color: '#64748b',
  },
  btnRow: {
    display: 'flex',
    alignItems: 'center',
    marginTop: '1rem',
  },
  successMessage: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.4rem',
    color: '#10b981',
    fontSize: '0.85rem',
    fontWeight: 600,
  },
  rightColumn: {
    display: 'flex',
    flexDirection: 'column',
  },
  skillsCard: {
    padding: '1.75rem',
    height: '100%',
  },
  addSkillRow: {
    display: 'flex',
    gap: '0.5rem',
    marginTop: '1rem',
    alignItems: 'center',
  },
  divider: {
    height: '1px',
    background: 'rgba(255, 255, 255, 0.05)',
    margin: '1.25rem 0',
  },
  skillsGrid: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '0.5rem',
    maxHeight: '340px',
    overflowY: 'auto',
    paddingRight: '0.5rem',
  },
  skillBadge: {
    background: 'rgba(255, 255, 255, 0.02)',
    border: '1px solid rgba(255, 255, 255, 0.05)',
    borderRadius: '8px',
    padding: '0.4rem 0.65rem',
    fontSize: '0.8rem',
    fontWeight: 600,
    color: '#cbd5e1',
    display: 'inline-flex',
    alignItems: 'center',
    gap: '0.4rem',
  },
  inferredLabel: {
    background: 'rgba(139, 92, 246, 0.12)',
    color: '#c084fc',
    fontSize: '0.6rem',
    fontWeight: 700,
    padding: '0.05rem 0.3rem',
    borderRadius: '4px',
    textTransform: 'uppercase',
  },
  removeSkillBtn: {
    background: 'transparent',
    border: 'none',
    color: '#64748b',
    cursor: 'pointer',
    display: 'flex',
    alignItems: 'center',
    padding: '0.1rem',
    borderRadius: '50%',
    transition: 'color 0.15s ease',
  },
  emptyPreview: {
    display: 'flex',
    flexDirection: 'column',
  }
};
const stylesHover: Record<string, React.CSSProperties> = {
  removeSkillBtnHover: {
    color: '#ef4444',
  }
};
