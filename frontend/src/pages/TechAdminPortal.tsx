import React, { useEffect, useState } from 'react';
import { Activity, AlertTriangle, CheckCircle2, ExternalLink, ShieldCheck, Wrench } from 'lucide-react';
import { NeoStatBox } from '../components/common/NeoStatBox';
import { api, type SystemMetricsResponse, type SystemReadyResponse } from '../api/api';

const checks = [
  { label: 'Authentication & RBAC', detail: 'JWT and role restrictions protect officer and admin APIs.', severity: 'LOW' },
  { label: 'API error visibility', detail: 'Unauthorized responses are surfaced to the operator for re-authentication.', severity: 'LOW' },
  { label: 'AI provider quota', detail: 'Hosted model quota can force local fallback processing.', severity: 'MEDIUM' },
  { label: 'Background workers', detail: 'Async worker infrastructure is not active in the current deployment.', severity: 'MEDIUM' },
];

export const TechAdminPortal: React.FC = () => {
  const [ready, setReady] = useState<SystemReadyResponse | null>(null);
  const [metrics, setMetrics] = useState<SystemMetricsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const refreshDiagnostics = async () => {
    setLoading(true);
    const [readyResult, metricsResult] = await Promise.all([
      api.getSystemReady().catch(() => null),
      api.getSystemMetrics().catch(() => null),
    ]);
    setReady(readyResult);
    setMetrics(metricsResult);
    setLoading(false);
  };

  useEffect(() => { refreshDiagnostics(); }, []);

  const dependencyCount = ready ? Object.values(ready.dependencies).filter(Boolean).length : 0;
  const dependencyTotal = ready ? Object.values(ready.dependencies).length : 3;

  return (
    <div>
      <div className="banner">
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><ShieldCheck size={20} /><span>TECHNOLOGY ADMINISTRATION & SECURITY</span></div>
        <button className="btn btn-secondary" onClick={refreshDiagnostics} disabled={loading}><Activity size={14} />{loading ? 'Checking...' : 'Run Diagnostics'}</button>
      </div>

      <div className="grid-cols-3" style={{ marginBottom: '24px' }}>
        <NeoStatBox label="DEPENDENCIES ONLINE" value={`${dependencyCount}/${dependencyTotal}`} badgeText={ready?.status === 'ready' ? 'READY' : 'DEGRADED'} badgeVariant={ready?.status === 'ready' ? 'primary' : 'danger'} subtext="Database, vector store, and AI provider" />
        <NeoStatBox label="DECISION THRESHOLD" value={metrics ? `${metrics.decision_threshold}` : '...'} badgeText="COSINE" badgeVariant="primary" subtext="Incident merge cutoff" />
        <NeoStatBox label="EMBEDDING DIMENSIONS" value={metrics?.embedding_dimensions || '...'} badgeText="VECTOR" badgeVariant="primary" subtext={metrics?.embedding_model || 'Awaiting metrics'} />
      </div>

      <div className="card" style={{ marginBottom: '24px' }}>
        <h2 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}><Wrench size={22} /> System Findings</h2>
        <div style={{ display: 'grid', gap: '12px' }}>
          {checks.map((check) => (
            <div key={check.label} style={{ display: 'flex', justifyContent: 'space-between', gap: '16px', alignItems: 'flex-start', padding: '14px 0', borderBottom: '1px solid var(--border-color)' }}>
              <div><strong>{check.label}</strong><p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>{check.detail}</p></div>
              <span className={`badge ${check.severity === 'MEDIUM' ? 'badge-warning' : 'badge-success'}`}>{check.severity}</span>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <h2 style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}><AlertTriangle size={22} /> Security & Operations</h2>
        <div style={{ display: 'grid', gap: '12px' }}>
          <p><CheckCircle2 size={16} style={{ color: 'var(--success)', verticalAlign: 'middle', marginRight: '8px' }} /> Security headers and rate limiting are active in the API.</p>
          <p><CheckCircle2 size={16} style={{ color: 'var(--success)', verticalAlign: 'middle', marginRight: '8px' }} /> Protected data routes require active role-authorized JWTs.</p>
          <a href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer" className="btn btn-secondary" style={{ width: 'fit-content' }}><ExternalLink size={16} /> Open API diagnostics</a>
        </div>
      </div>
    </div>
  );
};

export default TechAdminPortal;
