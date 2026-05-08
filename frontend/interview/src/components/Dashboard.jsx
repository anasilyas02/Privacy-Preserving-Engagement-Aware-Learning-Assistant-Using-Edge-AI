import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import toast from 'react-hot-toast';
import FocusMeter from './FocusMeter';
import './Dashboard.css';

const API_BASE = 'http://localhost:5000/api';
const api = axios.create({ baseURL: API_BASE });

const Dashboard = () => {
  const navigate = useNavigate();
  const [session, setSession] = useState(null);
  const [focusScore, setFocusScore] = useState(0);
  const [isActive, setIsActive] = useState(false);
  const [isHovered, setIsHovered] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [stats, setStats] = useState({
    totalSessions: 0,
    avgFocus: 0,
    completedInterviews: 0
  });
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const intervalRef = useRef(null);
  const statsIntervalRef = useRef(null);

  useEffect(() => {
    startCamera();
    fetchStats();

    // Refresh stats every 5 seconds to get updated data
    statsIntervalRef.current = setInterval(fetchStats, 5000);

    return () => {
      stopCamera();
      stopFrameCapture();
      if (statsIntervalRef.current) {
        clearInterval(statsIntervalRef.current);
      }
    };
  }, []);

  const fetchStats = async () => {
    try {
      const res = await api.get('/sessions');
      const sessions = res.data.sessions || [];
      if (sessions.length > 0) {
        const avgFocus = sessions.reduce((sum, s) => sum + (s.average_focus || 0), 0) / sessions.length;
        setStats({
          totalSessions: sessions.length,
          avgFocus: Math.round(avgFocus),
          completedInterviews: sessions.filter(s => s.questions_completed === 10).length
        });
      } else {
        setStats({
          totalSessions: 0,
          avgFocus: 0,
          completedInterviews: 0
        });
      }
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: 640, height: 480, frameRate: 15 }
      });
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
    } catch (error) {
      toast.error('Camera access denied. Please allow camera permissions.');
    }
  };

  const stopCamera = () => {
    if (videoRef.current?.srcObject) {
      videoRef.current.srcObject.getTracks().forEach(track => track.stop());
    }
  };

  const startFrameCapture = () => {
    if (intervalRef.current) clearInterval(intervalRef.current);
    intervalRef.current = setInterval(captureFrame, 500);
  };

  const stopFrameCapture = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  };

  const captureFrame = async () => {
    if (!session || !isActive || !videoRef.current) return;

    const canvas = canvasRef.current;
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;
    canvas.getContext('2d').drawImage(videoRef.current, 0, 0);

    try {
      const res = await api.post('/analyze-frame', {
        session_id: session.id,
        image: canvas.toDataURL('image/jpeg', 0.8)
      });
      setFocusScore(res.data.focus_score);
      if (res.data.warnings?.length) {
        toast(res.data.warnings[0], {
          icon: '⚠️',
          duration: 2000,
          style: {
            background: '#ff9800',
            color: '#fff',
          }
        });
      }
    } catch (error) {
      console.error('Frame error:', error);
    }
  };

  const startSession = async () => {
    setIsLoading(true);
    try {
      const res = await api.post('/start-session');
      setSession({ id: res.data.session_id, questions: res.data.questions });
      setIsActive(true);
      startFrameCapture();
      toast.success('Session started! Get ready for your assessment!', {
        duration: 3000,
        icon: '🎯'
      });
      setTimeout(() => {
        navigate(`/interview/${res.data.session_id}`);
      }, 500);
    } catch (error) {
      toast.error('Failed to start session. Please check backend connection.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="dashboard">
      {/* Animated Background */}
      <div className="animated-bg">
        <div className="gradient-sphere sphere-1"></div>
        <div className="gradient-sphere sphere-2"></div>
        <div className="gradient-sphere sphere-3"></div>
      </div>

      <div className="container">
        <header className="dashboard-header fade-in-down">
          <div className="logo-container">
            <div className="ai-icon pulse">
              <span>🤖</span>
            </div>
          </div>
          <h1 className="glow-text">
            Edge AI Learning Assistant
          </h1>
          <p className="subtitle">
            Real-time Focus Monitoring • Edge AI Processing • No Cloud Data
          </p>

          {/* Stats Cards */}
          <div className="stats-container fade-in-up">
            <div className="stat-card-horizontal">
              <div className="stat-icon">📊</div>
              <div className="stat-info">
                <div className="stat-value">{stats.totalSessions}</div>
                <div className="stat-label">Total Sessions</div>
              </div>
            </div>
            <div className="stat-card-horizontal">
              <div className="stat-icon">🎯</div>
              <div className="stat-info">
                <div className="stat-value">{stats.avgFocus}%</div>
                <div className="stat-label">Avg Focus</div>
              </div>
            </div>
            <div className="stat-card-horizontal">
              <div className="stat-icon">✅</div>
              <div className="stat-info">
                <div className="stat-value">{stats.completedInterviews}</div>
                <div className="stat-label">Completed</div>
              </div>
            </div>
          </div>
        </header>

        <div className="dashboard-content">
          <div className="video-section glass-card fade-in-left">
            <div className="section-header">
              <h3>
                <span className="header-icon">📹</span>
                Camera Feed
              </h3>
              <div className="camera-status">
                <span className="status-dot live"></span>
                Live
              </div>
            </div>
            <div className="video-wrapper">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className="video-feed"
              />
              <div className="video-overlay">
                <div className="focus-ring" style={{ opacity: focusScore / 100 }}></div>
              </div>
            </div>
            <div className="focus-container">
              <FocusMeter score={focusScore} />
            </div>
            <div className="focus-message" style={{
              opacity: focusScore > 0 ? 1 : 0.7,
              color: focusScore >= 70 ? '#4caf50' : focusScore >= 40 ? '#ff9800' : '#f44336'
            }}>
              {focusScore >= 80 ? '🌟 Excellent Focus!' :
                focusScore >= 60 ? '👍 Good Focus' :
                  focusScore >= 40 ? '📊 Fair Focus' :
                    focusScore > 0 ? '⚠️ Low Focus' :
                      '🎥 Waiting for face...'}
            </div>
          </div>

          <div className="info-section glass-card fade-in-right">
            <div className="section-header">
              <h3>
                <span className="header-icon">ℹ️</span>
                Assessment Information
              </h3>
            </div>

            <div className="features-list">
              <div className="feature-item">
                <div className="feature-icon">🎯</div>
                <div className="feature-content">
                  <strong>10 Professional Questions</strong>
                  <p>Industry-standard Assessment questions</p>
                </div>
              </div>
              <div className="feature-item">
                <div className="feature-icon">👁️</div>
                <div className="feature-content">
                  <strong>Real-time Focus Tracking</strong>
                  <p>Eye contact, head position, and attention monitoring</p>
                </div>
              </div>
              <div className="feature-item">
                <div className="feature-icon">🎤</div>
                <div className="feature-content">
                  <strong>Voice Recording</strong>
                  <p>Record and save your answers with audio</p>
                </div>
              </div>
              <div className="feature-item">
                <div className="feature-icon">📄</div>
                <div className="feature-content">
                  <strong>Multi-format Reports</strong>
                  <p>Export to PDF, JSON, CSV, TXT, HTML</p>
                </div>
              </div>
              <div className="feature-item">
                <div className="feature-icon">🔒</div>
                <div className="feature-content">
                  <strong>Privacy Preserving</strong>
                  <p>All processing on your device - no cloud data</p>
                </div>
              </div>
            </div>

            <button
              className={`btn-primary ${isHovered ? 'hover' : ''} ${isLoading ? 'loading' : ''}`}
              onClick={startSession}
              onMouseEnter={() => setIsHovered(true)}
              onMouseLeave={() => setIsHovered(false)}
              disabled={isLoading}
            >
              {isLoading ? (
                <>
                  <span className="spinner"></span>
                  Starting...
                </>
              ) : (
                <>
                  <span className="btn-icon">🎤</span>
                  Start Assessment
                  <span className="btn-arrow">→</span>
                </>
              )}
            </button>

            <div className="info-footer">
              <p>⚡ Powered by Edge AI | All data stays on your device</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Dashboard;