import React, { useState } from 'react';
import { X, ShieldAlert, Building2, Landmark, Users, LogIn } from 'lucide-react';
import { api, type UserRole } from '../../api/api';

interface LoginModalProps {
  isOpen: boolean;
  onClose: () => void;
  onLoginSuccess: (role: UserRole, username: string) => void;
}

export const LoginModal: React.FC<LoginModalProps> = ({ isOpen, onClose, onLoginSuccess }) => {
  const [loginType, setLoginType] = useState<'citizen' | 'admin' | 'official'>('citizen');
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [usernameOrEmail, setUsernameOrEmail] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const session = mode === 'login'
        ? await api.login(usernameOrEmail.trim(), password)
        : await api.register(email.trim(), usernameOrEmail.trim(), password);
      const expectedRole = loginType === 'citizen' ? 'CITIZEN' : loginType === 'admin' ? 'ADMIN' : 'OFFICER';
      if (session.role !== expectedRole) {
        api.clearToken();
        throw new Error(`This account is not a ${loginType} account.`);
      }
      onLoginSuccess(session.role, session.username);
      onClose();
    } catch (requestError: any) {
      setError(requestError.response?.data?.detail || requestError.message || 'Authentication failed. Check your details and try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="neo-modal-backdrop" onClick={onClose}>
      <h1 className="login-page-brand">NAGAR DRISHTI</h1>
      <h1 className="login-page-title">LOGIN</h1>
      <div className="neo-modal-content" onClick={(event) => event.stopPropagation()}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <ShieldAlert style={{ color: 'var(--accent-ai)' }} size={24} />
            <h2 style={{ fontSize: '1.2rem' }}>{mode === 'login' ? 'SELECT PORTAL' : 'CITIZEN REGISTRATION'}</h2>
          </div>
          <button onClick={onClose} className="neo-btn" style={{ padding: '0.2rem 0.5rem' }} aria-label="Close login dialog"><X size={18} /></button>
        </div>

        {error && <div role="alert" style={{ color: 'var(--accent-emergency)', fontWeight: 700, marginBottom: '1rem' }}>{error}</div>}

        {mode === 'login' && (
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '0.5rem', marginBottom: '1rem' }}>
            <button type="button" className="neo-btn" onClick={() => { setLoginType('citizen'); setError(null); }} style={{ borderColor: loginType === 'citizen' ? 'var(--accent-citizen)' : undefined, flexDirection: 'column', padding: '0.75rem 0.4rem' }}>
              <Users size={20} /><span style={{ fontSize: '0.7rem' }}>CITIZEN</span>
            </button>
            <button type="button" className="neo-btn" onClick={() => { setLoginType('admin'); setError(null); }} style={{ borderColor: loginType === 'admin' ? 'var(--accent-ai)' : undefined, flexDirection: 'column', padding: '0.75rem 0.4rem' }}>
              <Building2 size={20} /><span style={{ fontSize: '0.7rem' }}>TECH ADMIN</span>
            </button>
            <button type="button" className="neo-btn" onClick={() => { setLoginType('official'); setError(null); }} style={{ borderColor: loginType === 'official' ? 'var(--accent-warning)' : undefined, flexDirection: 'column', padding: '0.75rem 0.4rem' }}>
              <Landmark size={20} /><span style={{ fontSize: '0.7rem' }}>DEPARTMENT</span>
            </button>
          </div>
        )}

        {mode === 'login' && <p style={{ color: 'var(--text-muted)', fontSize: '0.82rem', marginBottom: '1rem' }}>
          {loginType === 'citizen' ? 'Submit and track your civic complaints.' : loginType === 'admin' ? 'Manage city technology, users, and system operations.' : 'Review incidents and coordinate your department response.'}
        </p>}

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div>
            <label className="neo-stat-label">USERNAME OR EMAIL</label>
            <input className="neo-input" placeholder="Username or email" value={usernameOrEmail} onChange={(event) => setUsernameOrEmail(event.target.value)} required minLength={3} />
          </div>
          {mode === 'register' && (
            <div>
              <label className="neo-stat-label">EMAIL</label>
              <input type="email" className="neo-input" placeholder="Email address" value={email} onChange={(event) => setEmail(event.target.value)} required />
            </div>
          )}
          <div>
            <label className="neo-stat-label">PASSWORD</label>
            <input type="password" className="neo-input" placeholder="Password" value={password} onChange={(event) => setPassword(event.target.value)} required minLength={8} />
          </div>
          <button type="submit" className="neo-btn neo-btn-ai" disabled={loading} style={{ justifyContent: 'center' }}>
            <LogIn size={16} /> {loading ? 'AUTHENTICATING...' : mode === 'login' ? 'LOG IN' : 'CREATE CITIZEN ACCOUNT'}
          </button>
        </form>

        <button className="neo-btn" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setLoginType('citizen'); setError(null); }} style={{ marginTop: '1rem', width: '100%', justifyContent: 'center' }}>
          {mode === 'login' ? 'Need a citizen account? Register' : 'Already registered? Log in'}
        </button>
      </div>
      <a className="about-link" href="/about.html">ABOUT</a>
    </div>
  );
};
