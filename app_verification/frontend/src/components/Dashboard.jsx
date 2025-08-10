import React, { useState, useEffect } from 'react';
import { 
  Instagram, LogOut, CheckCircle, Clock, XCircle, 
  Link, Copy, ExternalLink, RefreshCw, Plus, Trash2,
  Shield, AlertCircle
} from 'lucide-react';
import './Dashboard.css';

const API_URL = 'http://localhost:8003/api';

function Dashboard({ user, onLogout, onUserUpdate }) {
  const [instagramAccounts, setInstagramAccounts] = useState([]);
  const [showLinkModal, setShowLinkModal] = useState(false);
  const [linkingUsername, setLinkingUsername] = useState('');
  const [selectedMethod, setSelectedMethod] = useState('bio');
  const [verificationData, setVerificationData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [checkingStatus, setCheckingStatus] = useState({});
  const [stats, setStats] = useState(null);
  const [pollingActive, setPollingActive] = useState(false);
  const [pollingTimeLeft, setPollingTimeLeft] = useState(0);

  useEffect(() => {
    if (user) {
      setInstagramAccounts(user.instagram_accounts || []);
      fetchStats();
    }
  }, [user]);

  const fetchStats = async () => {
    try {
      const response = await fetch(`${API_URL}/stats`);
      if (response.ok) {
        const data = await response.json();
        setStats(data);
      }
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const startLinking = async () => {
    setError('');
    setLoading(true);

    try {
      const response = await fetch(`${API_URL}/instagram/link`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          instagram_username: linkingUsername,
          verification_method: selectedMethod
        })
      });

      const data = await response.json();

      if (response.ok) {
        setVerificationData(data);
        if (data.token) {
          navigator.clipboard.writeText(data.token);
        }
        // Start checking status
        startStatusPolling(data.verification_id);
      } else {
        setError(data.detail || 'Failed to start verification');
      }
    } catch (err) {
      setError('Network error. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const startStatusPolling = (verificationId) => {
    setCheckingStatus(prev => ({ ...prev, [verificationId]: true }));
    
    const interval = setInterval(async () => {
      try {
        const response = await fetch(`${API_URL}/instagram/verify/${verificationId}`, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('token')}`
          }
        });

        const data = await response.json();

        if (data.verified) {
          clearInterval(interval);
          setCheckingStatus(prev => ({ ...prev, [verificationId]: false }));
          setVerificationData(null);
          setShowLinkModal(false);
          setLinkingUsername('');
          onUserUpdate(); // Refresh user data
          alert('Instagram account verified successfully!');
        }
      } catch (error) {
        console.error('Error checking status:', error);
      }
    }, 5000); // Check every 5 seconds

    // Stop after 5 minutes
    setTimeout(() => {
      clearInterval(interval);
      setCheckingStatus(prev => ({ ...prev, [verificationId]: false }));
    }, 300000);
  };

  const checkVerificationStatus = async (verificationId) => {
    try {
      const response = await fetch(`${API_URL}/instagram/verify/${verificationId}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      const data = await response.json();
      
      if (data.verified) {
        onUserUpdate();
        alert('Account verified!');
      } else {
        alert(`Status: ${data.status}\n${data.message}`);
      }
    } catch (error) {
      console.error('Error checking status:', error);
    }
  };

  const unlinkAccount = async (username) => {
    if (!confirm(`Are you sure you want to unlink @${username}?`)) return;

    try {
      const response = await fetch(`${API_URL}/instagram/unlink/${username}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      if (response.ok) {
        onUserUpdate();
      }
    } catch (error) {
      console.error('Error unlinking account:', error);
    }
  };

  const copyToken = (token) => {
    navigator.clipboard.writeText(token);
    alert('Token copied to clipboard!');
  };

  const openInstagram = (username) => {
    window.open(`https://instagram.com/${username}`, '_blank');
  };

  const getStatusIcon = (status) => {
    switch(status) {
      case 'verified':
        return <CheckCircle className="status-icon verified" size={20} />;
      case 'pending':
        return <Clock className="status-icon pending" size={20} />;
      case 'failed':
        return <XCircle className="status-icon failed" size={20} />;
      default:
        return <Clock className="status-icon" size={20} />;
    }
  };

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div className="header-content">
          <div className="header-left">
            <Instagram size={32} className="logo" />
            <h1>Instagram Verifier</h1>
          </div>
          <div className="header-right">
            <div className="user-info">
              <span>@{user?.username}</span>
            </div>
            <button onClick={onLogout} className="logout-btn">
              <LogOut size={20} />
              Logout
            </button>
          </div>
        </div>
      </header>

      <div className="dashboard-content">
        {stats && (
          <div className="stats-grid">
            <div className="stat-card">
              <h3>Total Users</h3>
              <p className="stat-value">{stats.total_users}</p>
            </div>
            <div className="stat-card">
              <h3>Verified Accounts</h3>
              <p className="stat-value">{stats.verified_instagram_accounts}</p>
            </div>
            <div className="stat-card">
              <h3>Success Rate</h3>
              <p className="stat-value">{stats.verification_success_rate?.toFixed(1)}%</p>
            </div>
          </div>
        )}

        <div className="accounts-section">
          <div className="section-header">
            <h2>Linked Instagram Accounts</h2>
            <button 
              onClick={() => setShowLinkModal(true)} 
              className="add-btn"
            >
              <Plus size={20} />
              Link Account
            </button>
          </div>

          {instagramAccounts.length === 0 ? (
            <div className="empty-state">
              <Instagram size={48} className="empty-icon" />
              <p>No Instagram accounts linked yet</p>
              <button 
                onClick={() => setShowLinkModal(true)}
                className="primary-btn"
              >
                Link Your First Account
              </button>
            </div>
          ) : (
            <div className="accounts-grid">
              {instagramAccounts.map((account) => (
                <div key={account.instagram_username} className="account-card">
                  <div className="account-header">
                    <div className="account-info">
                      <h3>@{account.instagram_username}</h3>
                      <div className="account-status">
                        {getStatusIcon(account.verification_status)}
                        <span>{account.verification_status}</span>
                      </div>
                    </div>
                    {account.trust_score > 0 && (
                      <div className="trust-score">
                        <Shield size={16} />
                        <span>{account.trust_score}</span>
                      </div>
                    )}
                  </div>

                  <div className="account-actions">
                    <button 
                      onClick={() => openInstagram(account.instagram_username)}
                      className="action-btn"
                      title="Open Instagram"
                    >
                      <ExternalLink size={18} />
                    </button>
                    
                    {account.verification_status === 'pending' && (
                      <button 
                        onClick={() => checkVerificationStatus(account.verification_id)}
                        className="action-btn"
                        title="Check Status"
                        disabled={checkingStatus[account.verification_id]}
                      >
                        <RefreshCw size={18} className={checkingStatus[account.verification_id] ? 'spinning' : ''} />
                      </button>
                    )}
                    
                    <button 
                      onClick={() => unlinkAccount(account.instagram_username)}
                      className="action-btn danger"
                      title="Unlink Account"
                    >
                      <Trash2 size={18} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {showLinkModal && (
        <div className="modal-overlay" onClick={() => !verificationData && setShowLinkModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>Link Instagram Account</h2>
              {!verificationData && (
                <button 
                  onClick={() => setShowLinkModal(false)}
                  className="close-btn"
                >
                  ×
                </button>
              )}
            </div>

            {!verificationData ? (
              <>
                <div className="modal-body">
                  <div className="form-group">
                    <label>Instagram Username</label>
                    <input
                      type="text"
                      placeholder="Enter username (without @)"
                      value={linkingUsername}
                      onChange={(e) => setLinkingUsername(e.target.value)}
                    />
                  </div>

                  <div className="form-group">
                    <label>Verification Method</label>
                    <div className="method-options">
                      <label className="method-option">
                        <input
                          type="radio"
                          value="bio"
                          checked={selectedMethod === 'bio'}
                          onChange={(e) => setSelectedMethod(e.target.value)}
                        />
                        <div>
                          <strong>Bio Verification</strong>
                          <p>Add a code to your Instagram bio</p>
                        </div>
                      </label>
                      
                      <label className="method-option">
                        <input
                          type="radio"
                          value="dm"
                          checked={selectedMethod === 'dm'}
                          onChange={(e) => setSelectedMethod(e.target.value)}
                        />
                        <div>
                          <strong>DM Verification</strong>
                          <p>Reply to a DM with a code</p>
                        </div>
                      </label>
                      
                      <label className="method-option">
                        <input
                          type="radio"
                          value="comment"
                          checked={selectedMethod === 'comment'}
                          onChange={(e) => setSelectedMethod(e.target.value)}
                        />
                        <div>
                          <strong>Comment Verification</strong>
                          <p>Comment on a verification post</p>
                        </div>
                      </label>
                    </div>
                  </div>

                  {error && (
                    <div className="error-message">
                      <AlertCircle size={16} />
                      {error}
                    </div>
                  )}
                </div>

                <div className="modal-footer">
                  <button 
                    onClick={() => setShowLinkModal(false)}
                    className="secondary-btn"
                  >
                    Cancel
                  </button>
                  <button 
                    onClick={startLinking}
                    className="primary-btn"
                    disabled={!linkingUsername || loading}
                  >
                    {loading ? 'Starting...' : 'Start Verification'}
                  </button>
                </div>
              </>
            ) : (
              <div className="verification-progress">
                <div className="progress-icon">
                  <Clock size={48} className="spinning" />
                </div>
                
                <h3>Verification in Progress</h3>
                
                {verificationData.token && (
                  <div className="token-display">
                    <label>Your verification token:</label>
                    <div className="token-box">
                      <span className="token">{verificationData.token}</span>
                      <button 
                        onClick={() => copyToken(verificationData.token)}
                        className="copy-btn"
                      >
                        <Copy size={16} />
                      </button>
                    </div>
                    <p className="token-instruction">
                      {verificationData.next_step}
                    </p>
                  </div>
                )}

                <div className="verification-actions">
                  <button 
                    onClick={() => openInstagram(linkingUsername)}
                    className="primary-btn"
                  >
                    <Instagram size={20} />
                    Open Instagram
                  </button>
                  
                  <button 
                    onClick={() => {
                      setVerificationData(null);
                      setShowLinkModal(false);
                      setLinkingUsername('');
                    }}
                    className="secondary-btn"
                  >
                    Done
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default Dashboard;