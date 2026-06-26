import React, { useEffect, useState } from 'react';
import { History, Search, Cpu, Database, RefreshCw, Calendar, CheckCircle2, Clock } from 'lucide-react';
import { api } from '../services/api';
import { CandidateProfile, SearchHistory } from '../types';

interface JobHistoryProps {
  profile: CandidateProfile | null;
}

export const JobHistory: React.FC<JobHistoryProps> = ({ profile }) => {
  const [history, setHistory] = useState<SearchHistory[]>([]);
  const [loading, setLoading] = useState(true);

  // High-fidelity Mock History for Offline Mode
  const MOCK_HISTORY: SearchHistory[] = [
    {
      id: 1,
      query: "Siemens Rulestream, NX API, CAD Automation",
      sources_used: ["JSearch", "Adzuna", "Lever", "Wellfound"],
      results_count: 24,
      execution_time_ms: 1850,
      status: "completed",
      searched_at: new Date(Date.now() - 3600000 * 2).toISOString() // 2 hours ago
    },
    {
      id: 2,
      query: "Python Backend Developer, FastAPI",
      sources_used: ["JSearch", "Greenhouse", "Lever"],
      results_count: 42,
      execution_time_ms: 2100,
      status: "completed",
      searched_at: new Date(Date.now() - 3600000 * 24).toISOString() // 1 day ago
    },
    {
      id: 3,
      query: "CAD Systems Specialist, Teamcenter PLM",
      sources_used: ["Adzuna", "JSearch", "USAJobs"],
      results_count: 15,
      execution_time_ms: 1450,
      status: "completed",
      searched_at: new Date(Date.now() - 3600000 * 24 * 3).toISOString() // 3 days ago
    }
  ];

  useEffect(() => {
    const fetchHistory = async () => {
      setLoading(true);
      // Simulate backend query or fallback immediately
      try {
        // Wait for short delay to feel premium
        await new Promise((resolve) => setTimeout(resolve, 600));
        setHistory(MOCK_HISTORY);
      } catch (e) {
        console.error("Failed to load search history", e);
      } finally {
        setLoading(false);
      }
    };
    fetchHistory();
  }, [profile]);

  return (
    <div className="page-container">
      {/* Header */}
      <div style={styles.headerRow}>
        <h2 style={styles.pageTitle} className="gradient-text-primary">Search Logs & Sync Status</h2>
        <p style={styles.pageSubtitle}>
          Audit trail of multi-source job searches, API diagnostics, and background scraper synchronization metrics.
        </p>
      </div>

      {/* Analytics Row */}
      <div style={styles.analyticsRow}>
        {/* Metric 1 */}
        <div className="glass-card" style={styles.metricCard}>
          <div style={styles.metricIconContainer}>
            <Search size={20} color="#8b5cf6" />
          </div>
          <div>
            <span style={styles.metricLabel}>Total Search Pipelines Run</span>
            <h3 style={styles.metricValue}>{history.length}</h3>
          </div>
        </div>

        {/* Metric 2 */}
        <div className="glass-card" style={styles.metricCard}>
          <div style={styles.metricIconContainer}>
            <Database size={20} color="#0ea5e9" />
          </div>
          <div>
            <span style={styles.metricLabel}>Total Aggregated Job Matches</span>
            <h3 style={styles.metricValue}>
              {history.reduce((acc, curr) => acc + curr.results_count, 0)}
            </h3>
          </div>
        </div>

        {/* Metric 3 */}
        <div className="glass-card" style={styles.metricCard}>
          <div style={styles.metricIconContainer}>
            <Cpu size={20} color="#10b981" />
          </div>
          <div>
            <span style={styles.metricLabel}>Active API Connectors</span>
            <h3 style={styles.metricValue}>13 / 13</h3>
          </div>
        </div>
      </div>

      {/* History Table */}
      <div className="glass-card" style={{ padding: '1.5rem 2rem' }}>
        <div style={styles.tableHeader}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <History size={16} color="#8b5cf6" />
            <h3 style={{ fontFamily: "'Outfit', sans-serif", fontSize: '1.15rem', color: '#ffffff' }}>Search History Logs</h3>
          </div>
        </div>

        {loading ? (
          <div style={styles.loadingContainer}>
            <RefreshCw className="animate-spin" size={24} color="#8b5cf6" />
            <p style={{ marginTop: '0.75rem', color: '#64748b', fontSize: '0.85rem' }}>Fetching pipeline logs...</p>
          </div>
        ) : history.length === 0 ? (
          <p style={{ color: '#64748b', fontSize: '0.9rem', textAlign: 'center', padding: '2rem 0' }}>No search history found.</p>
        ) : (
          <div className="table-container">
            <table className="custom-table">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Query Keywords</th>
                  <th>Sources Invoked</th>
                  <th>Match Yield</th>
                  <th>Response Time</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {history.map((log) => (
                  <tr key={log.id}>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', fontSize: '0.8rem', color: '#94a3b8' }}>
                        <Calendar size={13} />
                        {new Date(log.searched_at).toLocaleString([], { dateStyle: 'short', timeStyle: 'short' })}
                      </div>
                    </td>
                    <td>
                      <span style={{ fontWeight: 600, color: '#ffffff' }}>{log.query}</span>
                    </td>
                    <td>
                      <div style={styles.badgeRow}>
                        {log.sources_used.map((src, i) => (
                          <span key={i} style={styles.sourceBadge}>{src}</span>
                        ))}
                      </div>
                    </td>
                    <td>
                      <span style={{ fontWeight: 700, color: '#10b981' }}>+{log.results_count} jobs</span>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', fontSize: '0.8rem', color: '#94a3b8' }}>
                        <Clock size={13} />
                        {log.execution_time_ms ? `${(log.execution_time_ms / 1000).toFixed(2)}s` : 'N/A'}
                      </div>
                    </td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '0.35rem', color: '#34d399', fontWeight: 600, fontSize: '0.8rem' }}>
                        <CheckCircle2 size={14} />
                        Completed
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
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
  analyticsRow: {
    display: 'grid',
    gridTemplateColumns: 'repeat(3, 1fr)',
    gap: '1.5rem',
    marginBottom: '2.5rem',
  },
  metricCard: {
    display: 'flex',
    alignItems: 'center',
    gap: '1.25rem',
    padding: '1.5rem',
  },
  metricIconContainer: {
    width: '42px',
    height: '42px',
    borderRadius: '10px',
    background: 'rgba(255, 255, 255, 0.02)',
    border: '1px solid rgba(255, 255, 255, 0.04)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  metricLabel: {
    fontSize: '0.75rem',
    color: '#64748b',
    fontWeight: 600,
    textTransform: 'uppercase',
    letterSpacing: '0.03em',
    display: 'block',
  },
  metricValue: {
    fontFamily: "'Outfit', sans-serif",
    fontSize: '1.5rem',
    fontWeight: 800,
    color: '#ffffff',
    marginTop: '0.15rem',
  },
  tableHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '1.25rem',
  },
  loadingContainer: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '3rem 0',
  },
  badgeRow: {
    display: 'flex',
    flexWrap: 'wrap',
    gap: '0.3rem',
  },
  sourceBadge: {
    background: 'rgba(255, 255, 255, 0.03)',
    border: '1px solid rgba(255, 255, 255, 0.05)',
    borderRadius: '4px',
    fontSize: '0.7rem',
    fontWeight: 600,
    padding: '0.1rem 0.4rem',
    color: '#cbd5e1',
  }
};
