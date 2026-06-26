import React, { useState, useRef } from 'react';
import { Upload, FileText, CheckCircle2, AlertCircle, RefreshCw, Eye, BookOpen, Briefcase, Award } from 'lucide-react';
import { api } from '../services/api';
import { CandidateProfile } from '../types';

interface UploadResumeProps {
  onProfileExtracted: (profile: CandidateProfile) => void;
}

export const UploadResume: React.FC<UploadResumeProps> = ({ onProfileExtracted }) => {
  const [dragActive, setDragActive] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [status, setStatus] = useState<'idle' | 'uploaded' | 'extracting' | 'completed' | 'failed'>('idle');
  const [errorMsg, setErrorMsg] = useState('');
  const [extractedProfile, setExtractedProfile] = useState<CandidateProfile | null>(null);
  const [activeTab, setActiveTab] = useState<'details' | 'skills' | 'experience'>('details');

  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      validateAndSetFile(droppedFile);
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    e.preventDefault();
    if (e.target.files && e.target.files[0]) {
      validateAndSetFile(e.target.files[0]);
    }
  };

  const validateAndSetFile = (selectedFile: File) => {
    const ext = selectedFile.name.split('.').pop()?.toLowerCase();
    if (ext !== 'pdf' && ext !== 'docx' && ext !== 'txt') {
      setErrorMsg('Only PDF, DOCX, or TXT files are accepted.');
      setStatus('failed');
      return;
    }
    
    if (selectedFile.size > 10 * 1024 * 1024) {
      setErrorMsg('File size exceeds the 10MB limit.');
      setStatus('failed');
      return;
    }

    setFile(selectedFile);
    setErrorMsg('');
    setStatus('idle');
    setProgress(0);
  };

  const handleUploadClick = () => {
    fileInputRef.current?.click();
  };

  const triggerUploadAndExtract = async () => {
    if (!file) return;
    setUploading(true);
    setStatus('uploaded');
    
    // Simulate upload progress
    const interval = setInterval(() => {
      setProgress((prev) => {
        if (prev >= 100) {
          clearInterval(interval);
          return 100;
        }
        return prev + 10;
      });
    }, 150);

    try {
      // 1. Upload Resume
      const uploadRes = await api.uploadResume(file);
      const resumeId = uploadRes.id;
      
      // Wait for simulated progress to hit 100%
      await new Promise(resolve => setTimeout(resolve, 1600));
      
      // 2. Extract Profile
      setStatus('extracting');
      const extractRes = await api.extractProfile(resumeId);
      
      if (extractRes.success && extractRes.data) {
        setExtractedProfile(extractRes.data);
        onProfileExtracted(extractRes.data);
        setStatus('completed');
      } else {
        throw new Error("Failed to parse resume details");
      }
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to process resume. Please try again.");
      setStatus('failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="page-container">
      <div style={styles.grid}>
        {/* Left Side: Drag & Drop Zone */}
        <div style={styles.uploadSection}>
          <div className="glass-card" style={styles.card}>
            <h3 style={styles.cardTitle}>Upload Candidate Resume</h3>
            <p style={styles.cardSubtitle}>Drag and drop your professional CV to build your AI profile.</p>
            
            <div 
              style={{
                ...styles.dropZone,
                ...(dragActive ? styles.dropZoneActive : {}),
                ...(status === 'failed' ? styles.dropZoneError : {}),
                ...(status === 'completed' ? styles.dropZoneSuccess : {})
              }}
              onDragEnter={handleDrag}
              onDragOver={handleDrag}
              onDragLeave={handleDrag}
              onDrop={handleDrop}
              onClick={handleUploadClick}
            >
              <input 
                type="file" 
                ref={fileInputRef}
                style={{ display: 'none' }}
                accept=".pdf,.docx,.txt"
                onChange={handleChange}
              />
              
              {status === 'completed' ? (
                <CheckCircle2 size={44} color="#10b981" style={{ marginBottom: '1rem' }} />
              ) : status === 'failed' ? (
                <AlertCircle size={44} color="#ef4444" style={{ marginBottom: '1rem' }} />
              ) : (
                <Upload size={44} color={dragActive ? "#8b5cf6" : "#475569"} style={{ marginBottom: '1rem', transition: 'color 0.2s ease' }} />
              )}
              
              {file ? (
                <span style={styles.fileName}>{file.name}</span>
              ) : (
                <span style={styles.dropText}>Drag & drop your file here, or <span style={styles.browseText}>browse</span></span>
              )}
              <span style={styles.formatText}>Supports PDF, DOCX, TXT up to 10MB</span>
            </div>

            {/* Error Message */}
            {status === 'failed' && (
              <div style={styles.errorBanner}>
                <AlertCircle size={16} />
                <span>{errorMsg}</span>
              </div>
            )}

            {/* Progress Bar */}
            {(status === 'uploaded' || status === 'extracting') && (
              <div style={styles.progressContainer}>
                <div style={styles.progressLabelRow}>
                  <span style={styles.progressText}>
                    {status === 'uploaded' ? "Uploading file..." : "Running AI field extraction..."}
                  </span>
                  <span style={styles.progressPercent}>{status === 'uploaded' ? `${progress}%` : ""}</span>
                </div>
                <div style={styles.progressBarBg}>
                  <div 
                    style={{ 
                      ...styles.progressBarFill, 
                      width: status === 'uploaded' ? `${progress}%` : '90%',
                      background: status === 'extracting' ? 'linear-gradient(90deg, #8b5cf6 0%, #0ea5e9 100%)' : '#8b5cf6'
                    }} 
                  />
                </div>
              </div>
            )}

            {/* Action Button */}
            {file && (status === 'idle' || status === 'failed') && (
              <button 
                className="btn-primary" 
                style={styles.actionBtn}
                onClick={triggerUploadAndExtract}
                disabled={uploading}
              >
                {uploading ? <RefreshCw className="animate-spin" size={16} /> : <FileText size={16} />}
                Extract Profile Details
              </button>
            )}
          </div>
        </div>

        {/* Right Side: Extracted Profile Preview */}
        <div style={styles.previewSection}>
          <div className="glass-card" style={{ ...styles.card, height: '100%' }}>
            {extractedProfile ? (
              <div style={styles.profileContainer}>
                <h3 style={styles.cardTitle}>Extracted Profile Preview</h3>
                <p style={styles.cardSubtitle}>Verify the structured data extracted by the AI pipeline.</p>
                
                {/* Tabs */}
                <div style={styles.tabsRow}>
                  <button 
                    style={{ ...styles.tabBtn, ...(activeTab === 'details' ? styles.activeTabBtn : {}) }}
                    onClick={() => setActiveTab('details')}
                  >
                    <BookOpen size={14} /> Details
                  </button>
                  <button 
                    style={{ ...styles.tabBtn, ...(activeTab === 'skills' ? styles.activeTabBtn : {}) }}
                    onClick={() => setActiveTab('skills')}
                  >
                    <Award size={14} /> Skills
                  </button>
                  <button 
                    style={{ ...styles.tabBtn, ...(activeTab === 'experience' ? styles.activeTabBtn : {}) }}
                    onClick={() => setActiveTab('experience')}
                  >
                    <Briefcase size={14} /> Work History
                  </button>
                </div>

                {/* Tab Contents */}
                <div style={styles.tabContent}>
                  {activeTab === 'details' && (
                    <div style={styles.detailsTab}>
                      <div style={styles.detailItem}>
                        <span style={styles.detailLabel}>Full Name</span>
                        <p style={styles.detailVal}>{extractedProfile.name}</p>
                      </div>
                      <div style={styles.detailItem}>
                        <span style={styles.detailLabel}>Contact Email</span>
                        <p style={styles.detailVal}>{extractedProfile.email}</p>
                      </div>
                      <div style={styles.detailItem}>
                        <span style={styles.detailLabel}>Current Title</span>
                        <p style={styles.detailVal}>{extractedProfile.current_title || 'Not specified'}</p>
                      </div>
                      <div style={styles.detailItem}>
                        <span style={styles.detailLabel}>Target Location</span>
                        <p style={styles.detailVal}>{extractedProfile.location || 'Not specified'}</p>
                      </div>
                      <div style={styles.detailItem}>
                        <span style={styles.detailLabel}>Expected Salary</span>
                        <p style={styles.detailVal}>
                          {extractedProfile.salary_expectation ? `$${extractedProfile.salary_expectation.toLocaleString()}` : 'Not specified'}
                        </p>
                      </div>
                      <div style={styles.detailItem}>
                        <span style={styles.detailLabel}>Professional Summary</span>
                        <p style={{ ...styles.detailVal, fontSize: '0.85rem', lineHeight: 1.5, color: '#94a3b8' }}>
                          {extractedProfile.summary || 'Not specified'}
                        </p>
                      </div>
                    </div>
                  )}

                  {activeTab === 'skills' && (
                    <div style={styles.skillsTab}>
                      <div style={styles.skillsGrid}>
                        {extractedProfile.skills.map((skill, index) => (
                          <div key={index} style={styles.skillBadge}>
                            <span>{skill.name}</span>
                            {skill.is_inferred && <span style={styles.inferredLabel}>inferred</span>}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {activeTab === 'experience' && (
                    <div style={styles.expTab}>
                      {extractedProfile.experience.map((exp, index) => (
                        <div key={index} style={styles.expItem}>
                          <div style={styles.expHeader}>
                            <h4 style={styles.expTitle}>{exp.title}</h4>
                            <span style={styles.expDuration}>{exp.start_date} - {exp.is_current ? 'Present' : exp.end_date}</span>
                          </div>
                          <p style={styles.expCompany}>{exp.company} &bull; {exp.location}</p>
                          <p style={styles.expDesc}>{exp.description}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ) : (
              <div style={styles.emptyPreview}>
                <Eye size={48} color="#1e293b" style={{ marginBottom: '1rem' }} />
                <h4 style={{ color: '#64748b', fontWeight: 600 }}>Profile Not Extracted</h4>
                <p style={{ color: '#475569', fontSize: '0.85rem', marginTop: '0.25rem', textAlign: 'center', maxWidth: '280px' }}>
                  Upload a resume file and trigger the extraction to preview candidate dossier.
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
  grid: {
    display: 'grid',
    gridTemplateColumns: '1fr 1fr',
    gap: '2rem',
    alignItems: 'stretch',
    minHeight: 'calc(100vh - 180px)',
  },
  uploadSection: {
    display: 'flex',
    flexDirection: 'column',
  },
  previewSection: {
    display: 'flex',
    flexDirection: 'column',
  },
  card: {
    display: 'flex',
    flexDirection: 'column',
    flex: 1,
  },
  cardTitle: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.2rem',
    fontWeight: 700,
  },
  cardSubtitle: {
    fontSize: '0.8rem',
    color: '#64748b',
    marginTop: '0.25rem',
    marginBottom: '1.5rem',
  },
  dropZone: {
    border: '2px dashed rgba(255, 255, 255, 0.08)',
    borderRadius: '12px',
    background: 'rgba(255, 255, 255, 0.01)',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '3rem 2rem',
    cursor: 'pointer',
    transition: 'all 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
    textAlign: 'center',
    marginBottom: '1.5rem',
  },
  dropZoneActive: {
    borderColor: '#8b5cf6',
    background: 'rgba(139, 92, 246, 0.03)',
    boxShadow: '0 0 20px rgba(139, 92, 246, 0.15)',
  },
  dropZoneError: {
    borderColor: '#ef4444',
    background: 'rgba(239, 68, 68, 0.02)',
  },
  dropZoneSuccess: {
    borderColor: '#10b981',
    background: 'rgba(16, 185, 129, 0.02)',
  },
  dropText: {
    fontSize: '0.95rem',
    fontWeight: 500,
    color: '#94a3b8',
  },
  browseText: {
    color: '#8b5cf6',
    fontWeight: 600,
    textDecoration: 'underline',
  },
  formatText: {
    fontSize: '0.75rem',
    color: '#475569',
    marginTop: '0.5rem',
    fontWeight: 500,
  },
  fileName: {
    fontSize: '0.95rem',
    fontWeight: 600,
    color: '#ffffff',
    textDecoration: 'underline',
    wordBreak: 'break-all',
  },
  actionBtn: {
    width: '100%',
    justifyContent: 'center',
    marginTop: 'auto',
  },
  errorBanner: {
    display: 'flex',
    alignItems: 'center',
    gap: '0.5rem',
    background: 'rgba(239, 68, 68, 0.1)',
    color: '#f87171',
    border: '1px solid rgba(239, 68, 68, 0.2)',
    padding: '0.75rem 1rem',
    borderRadius: '8px',
    fontSize: '0.85rem',
    fontWeight: 500,
    marginBottom: '1.25rem',
  },
  progressContainer: {
    marginBottom: '1.5rem',
  },
  progressLabelRow: {
    display: 'flex',
    justifyContent: 'space-between',
    fontSize: '0.85rem',
    fontWeight: 500,
    color: '#cbd5e1',
    marginBottom: '0.5rem',
  },
  progressText: {
    color: '#a78bfa',
  },
  progressPercent: {
    fontWeight: 700,
  },
  progressBarBg: {
    height: '6px',
    background: 'rgba(255, 255, 255, 0.05)',
    borderRadius: '9999px',
    overflow: 'hidden',
  },
  progressBarFill: {
    height: '100%',
    borderRadius: '9999px',
    transition: 'width 0.2s ease',
  },
  profileContainer: {
    display: 'flex',
    flexDirection: 'column',
    height: '100%',
  },
  tabsRow: {
    display: 'flex',
    gap: '0.5rem',
    background: 'rgba(255, 255, 255, 0.02)',
    padding: '0.35rem',
    borderRadius: '8px',
    border: '1px solid var(--border-color)',
    marginBottom: '1.25rem',
  },
  tabBtn: {
    flex: 1,
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '0.4rem',
    background: 'transparent',
    border: 'none',
    color: '#64748b',
    fontFamily: 'var(--font-body)',
    fontSize: '0.8rem',
    fontWeight: 600,
    padding: '0.5rem',
    borderRadius: '6px',
    cursor: 'pointer',
    transition: 'all 0.15s ease',
  },
  activeTabBtn: {
    background: 'rgba(255, 255, 255, 0.04)',
    color: '#ffffff',
    border: '1px solid rgba(255, 255, 255, 0.05)',
  },
  tabContent: {
    flex: 1,
    overflowY: 'auto',
    maxHeight: '340px',
    paddingRight: '0.5rem',
  },
  detailsTab: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1rem',
  },
  detailItem: {
    display: 'flex',
    flexDirection: 'column',
    gap: '0.25rem',
  },
  detailLabel: {
    fontSize: '0.75rem',
    color: '#475569',
    fontWeight: 600,
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
  },
  detailVal: {
    fontSize: '0.9rem',
    fontWeight: 600,
    color: '#ffffff',
  },
  skillsTab: {
    padding: '0.25rem 0',
  },
  skillsGrid: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '0.5rem',
  },
  skillBadge: {
    background: 'rgba(255,255,255,0.03)',
    border: '1px solid rgba(255,255,255,0.06)',
    borderRadius: '8px',
    padding: '0.45rem 0.75rem',
    fontSize: '0.85rem',
    fontWeight: 500,
    color: '#cbd5e1',
    display: 'inline-flex',
    alignItems: 'center',
    gap: '0.4rem',
  },
  inferredLabel: {
    background: 'rgba(139, 92, 246, 0.15)',
    color: '#c084fc',
    fontSize: '0.65rem',
    fontWeight: 700,
    padding: '0.1rem 0.35rem',
    borderRadius: '4px',
    textTransform: 'uppercase',
  },
  expTab: {
    display: 'flex',
    flexDirection: 'column',
    gap: '1.25rem',
  },
  expItem: {
    borderBottom: '1px solid rgba(255,255,255,0.04)',
    paddingBottom: '1rem',
  },
  expHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  expTitle: {
    fontSize: '0.9rem',
    fontWeight: 700,
    color: '#ffffff',
  },
  expDuration: {
    fontSize: '0.75rem',
    color: '#475569',
    fontWeight: 600,
  },
  expCompany: {
    fontSize: '0.8rem',
    color: '#8b5cf6',
    fontWeight: 500,
    marginTop: '0.15rem',
  },
  expDesc: {
    fontSize: '0.8rem',
    color: '#94a3b8',
    lineHeight: 1.4,
    marginTop: '0.5rem',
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
