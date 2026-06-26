import React, { useState, useEffect } from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Sidebar } from './components/Sidebar';
import { Header } from './components/Header';
import { Dashboard } from './pages/Dashboard';
import { UploadResume } from './pages/UploadResume';
import { JobMatches } from './pages/JobMatches';
import { SavedJobs } from './pages/SavedJobs';
import { SkillGap } from './pages/SkillGap';
import { ATSScore } from './pages/ATSScore';
import { InterviewPrep } from './pages/InterviewPrep';
import { CoverLetter } from './pages/CoverLetter';
import { JobHistory } from './pages/JobHistory';
import { Settings } from './pages/Settings';
import { CandidateProfile } from './types';
import { api } from './services/api';
import { BackendOfflineView } from './components/BackendOfflineView';

export const App: React.FC = () => {
  const [profile, setProfile] = useState<CandidateProfile | null>(null);
  const [isBackendOffline, setIsBackendOffline] = useState<boolean>(false);
  
  // Shared job context for AI features (ATS Score, Skill Gap, Interview Prep, Cover Letter)
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null);
  const [selectedJobCompany, setSelectedJobCompany] = useState<string>('');
  const [selectedJobTitle, setSelectedJobTitle] = useState<string>('');

  const fetchDefaultProfile = async () => {
    try {
      const res = await api.getProfile(1);
      if (res && res.success && res.data) {
        setProfile(res.data);
        setIsBackendOffline(false);
        
        // Pre-select the first job match from Boeing as our default context
        setSelectedJobId(101);
        setSelectedJobTitle("Senior CAD Automation Specialist");
        setSelectedJobCompany("Boeing");
      } else {
        setIsBackendOffline(true);
      }
    } catch (err) {
      console.error("Error fetching default profile", err);
      setIsBackendOffline(true);
      throw err;
    }
  };

  // Fetch default profile on startup
  useEffect(() => {
    fetchDefaultProfile().catch(() => {});
  }, []);

  const handleProfileExtracted = (newProfile: CandidateProfile) => {
    setProfile(newProfile);
  };

  const handleProfileUpdated = (updatedProfile: CandidateProfile) => {
    setProfile(updatedProfile);
  };

  const handleSelectJobForAnalysis = (jobId: number, company: string, title: string, _desc: string) => {
    setSelectedJobId(jobId);
    setSelectedJobCompany(company);
    setSelectedJobTitle(title);
  };

  return (
    <BrowserRouter>
      <div style={styles.appLayout}>
        {/* Persistent Sidebar */}
        <Sidebar />

        {/* Main Content Area */}
        <div style={styles.contentWrapper}>
          {/* Sticky Header */}
          <Header profile={profile} />

          {/* Page Routing */}
          <main style={styles.mainContent}>
            {isBackendOffline ? (
              <BackendOfflineView onRetry={fetchDefaultProfile} />
            ) : (
              <Routes>
                <Route path="/" element={<Dashboard profile={profile} />} />
                
                <Route 
                  path="/upload" 
                  element={<UploadResume onProfileExtracted={handleProfileExtracted} />} 
                />
                
                <Route 
                  path="/matches" 
                  element={
                    <JobMatches 
                      profile={profile} 
                      onSelectJobForAnalysis={handleSelectJobForAnalysis} 
                    />
                  } 
                />
                
                <Route path="/saved" element={<SavedJobs />} />
                
                <Route 
                  path="/skill-gap" 
                  element={
                    <SkillGap 
                      profile={profile} 
                      selectedJobId={selectedJobId} 
                      selectedJobCompany={selectedJobCompany}
                      selectedJobTitle={selectedJobTitle}
                    />
                  } 
                />
                
                <Route 
                  path="/ats-score" 
                  element={
                    <ATSScore 
                      profile={profile} 
                      selectedJobId={selectedJobId} 
                      selectedJobCompany={selectedJobCompany}
                      selectedJobTitle={selectedJobTitle}
                    />
                  } 
                />
                
                <Route 
                  path="/interview" 
                  element={
                    <InterviewPrep 
                      profile={profile} 
                      selectedJobId={selectedJobId} 
                      selectedJobCompany={selectedJobCompany}
                      selectedJobTitle={selectedJobTitle}
                    />
                  } 
                />
                
                <Route 
                  path="/cover-letter" 
                  element={
                    <CoverLetter 
                      profile={profile} 
                      selectedJobId={selectedJobId} 
                      selectedJobCompany={selectedJobCompany}
                      selectedJobTitle={selectedJobTitle}
                    />
                  } 
                />
                
                <Route path="/history" element={<JobHistory profile={profile} />} />
                
                <Route 
                  path="/settings" 
                  element={
                    <Settings 
                      profile={profile} 
                      onProfileUpdated={handleProfileUpdated} 
                    />
                  } 
                />
                
                {/* Fallback Redirect */}
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            )}
          </main>
        </div>
      </div>
    </BrowserRouter>
  );
};

const styles: Record<string, React.CSSProperties> = {
  appLayout: {
    display: 'flex',
    minHeight: '100vh',
    background: '#090d16',
    color: '#e2e8f0',
  },
  contentWrapper: {
    marginLeft: '260px', // Matches Sidebar width
    flex: 1,
    display: 'flex',
    flexDirection: 'column',
    minWidth: 0, // Prevents flex item from expanding beyond viewport
  },
  mainContent: {
    flex: 1,
    paddingBottom: '3rem',
  },
};
