import React, { useState } from 'react';
import { Cpu, Play, Search, Database, AlertCircle } from 'lucide-react';
import { api, type AnalysisResponse } from '../api/api';

const SAMPLE_TEXTS = [
  'Water pipe burst near Sector 15 main market, street is flooding quickly!',
  'Pothole on main road causing heavy traffic delay outside Sector 15 entrance.',
  'Garbage containers overflowing in Ward 8 residential lane for 2 days.',
];

export const IntelligenceExplorerPage: React.FC = () => {
  const [customText, setCustomText] = useState(SAMPLE_TEXTS[0]);
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleRunAnalysis = async () => {
    if (customText.trim().length < 5) {
      setError('Enter at least five characters to analyze.');
      return;
    }
    setIsAnalyzing(true);
    setError(null);
    try {
      setAnalysis(await api.analyzeComplaint(customText.trim()));
    } catch (requestError: any) {
      console.error('Analysis request failed:', requestError);
      setError(requestError.response?.data?.detail || 'Unable to analyze this complaint.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  return (
    <div style={{ maxWidth: '1100px', margin: '0 auto' }}>
      <div className="banner"><div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><Cpu size={20} /><span>LIVE AI ANALYSIS & DEDUPLICATION</span></div><span>{analysis?.provider || 'Ready'}</span></div>
      <div className="card" style={{ marginBottom: '32px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}><Search style={{ color: 'var(--primary)' }} size={24} /><h2 style={{ fontSize: '1.25rem', margin: 0 }}>Analyze Citizen Complaint</h2></div>
        <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap', marginBottom: '20px' }}>
          {SAMPLE_TEXTS.map((sample, index) => <button key={sample} onClick={() => setCustomText(sample)} className="btn btn-secondary" style={{ fontSize: '12px' }}>Sample #{index + 1}</button>)}
        </div>
        <textarea className="form-textarea" value={customText} onChange={(event) => setCustomText(event.target.value)} placeholder="Type a municipal complaint..." />
        {error && <div role="alert" style={{ color: 'var(--danger)', fontWeight: 700, marginTop: '12px', display: 'flex', gap: '8px' }}><AlertCircle size={18} />{error}</div>}
        <button className="btn btn-primary" onClick={handleRunAnalysis} disabled={isAnalyzing} style={{ width: '100%', justifyContent: 'center', marginTop: '20px', fontSize: '16px', padding: '12px' }}><Play size={18} />{isAnalyzing ? 'Analyzing...' : 'Analyze With Backend AI'}</button>
      </div>
      {analysis && <>
        <div className="card" style={{ marginBottom: '32px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}><Cpu size={20} style={{ color: 'var(--primary)' }} /><h3 style={{ margin: 0 }}>Extracted Issue</h3></div>
          <p><strong>Department:</strong> {analysis.metadata?.department || 'Unknown'}</p>
          <p><strong>Issue:</strong> {analysis.metadata?.issue_type || 'Unknown'}</p>
          <p><strong>Priority:</strong> {analysis.metadata?.priority || 'Unknown'}</p>
          <p><strong>Location:</strong> {analysis.metadata?.location || 'Unknown'}</p>
          <p><strong>Summary:</strong> {analysis.metadata?.summary || 'Unavailable'}</p>
          <small>{analysis.embedding_model} | {analysis.embedding_dimensions} dimensions{analysis.used_fallback ? ' | local fallback' : ''}</small>
        </div>
        <div className="card">
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}><Database size={20} style={{ color: 'var(--primary)' }} /><h3 style={{ margin: 0 }}>Similarity Matches</h3></div>
          {analysis.matches.length === 0 ? <p>No complaints exceeded the similarity threshold.</p> : analysis.matches.map((match) => <div key={match.complaint_id} style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-color)', padding: '12px 0' }}><span>{match.complaint_id}</span><strong>{match.score.toFixed(3)}</strong></div>)}
        </div>
      </>}
    </div>
  );
};

export default IntelligenceExplorerPage;
