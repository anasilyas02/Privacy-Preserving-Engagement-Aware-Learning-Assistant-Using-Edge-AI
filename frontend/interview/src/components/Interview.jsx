import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import toast from 'react-hot-toast';
import FocusMeter from './FocusMeter';
import './Interview.css';

const API_BASE = 'http://localhost:5000/api';
const api = axios.create({ baseURL: API_BASE });

const Interview = () => {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [questions, setQuestions] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answer, setAnswer] = useState('');
  const [isRecording, setIsRecording] = useState(false);
  const [focusScore, setFocusScore] = useState(0);
  const [completed, setCompleted] = useState(false);
  
  // New state for analytics
  const [focusHistory, setFocusHistory] = useState([]);
  const [engagementLevel, setEngagementLevel] = useState('neutral');
  const [attentionMetrics, setAttentionMetrics] = useState({
    eyeContact: 0,
    headPosition: 0,
    facialExpression: 0,
    posture: 0
  });
  const [engagementDistribution, setEngagementDistribution] = useState({
    focused: 0,
    distracted: 0,
    neutral: 0
  });
  const [focusTrend, setFocusTrend] = useState([]);
  const [showAnalytics, setShowAnalytics] = useState(true);
  
  const mediaRecorder = useRef(null);
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const intervalRef = useRef(null);
  const analyticsIntervalRef = useRef(null);

  useEffect(() => {
    loadSession();
    startCamera();
    startFrameCapture();
    startAnalyticsCapture();
    return () => {
      stopCamera();
      stopFrameCapture();
      stopAnalyticsCapture();
    };
  }, []);

  const startCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      if (videoRef.current) videoRef.current.srcObject = stream;
    } catch (error) {
      toast.error('Camera access denied');
    }
  };

  const stopCamera = () => {
    if (videoRef.current?.srcObject) {
      videoRef.current.srcObject.getTracks().forEach(t => t.stop());
    }
  };

  const startFrameCapture = () => {
    intervalRef.current = setInterval(async () => {
      if (!videoRef.current) return;
      const canvas = canvasRef.current;
      canvas.width = videoRef.current.videoWidth;
      canvas.height = videoRef.current.videoHeight;
      canvas.getContext('2d').drawImage(videoRef.current, 0, 0);
      
      try {
        const res = await api.post('/analyze-frame', {
          session_id: sessionId,
          image: canvas.toDataURL('image/jpeg', 0.8)
        });
        
        const newScore = res.data.focus_score;
        setFocusScore(newScore);
        
        // Update focus history
        setFocusHistory(prev => [...prev, { 
          timestamp: Date.now(), 
          score: newScore,
          questionIndex: currentIndex 
        }].slice(-50)); // Keep last 50 entries
        
        // Update engagement distribution
        updateEngagementDistribution(newScore);
        
        // Update attention metrics
        if (res.data.metrics) {
          setAttentionMetrics({
            eyeContact: res.data.metrics.eye_contact || 0,
            headPosition: res.data.metrics.head_position || 0,
            facialExpression: res.data.metrics.facial_expression || 0,
            posture: res.data.metrics.posture || 0
          });
        }
        
        // Determine engagement level
        determineEngagementLevel(newScore);
        
      } catch (error) {
        console.error('Frame error:', error);
      }
    }, 500);
  };

  const stopFrameCapture = () => {
    if (intervalRef.current) clearInterval(intervalRef.current);
  };

  const startAnalyticsCapture = () => {
    analyticsIntervalRef.current = setInterval(() => {
      updateFocusTrend();
    }, 3000); // Update trend every 3 seconds
  };

  const stopAnalyticsCapture = () => {
    if (analyticsIntervalRef.current) clearInterval(analyticsIntervalRef.current);
  };

  const updateEngagementDistribution = (score) => {
    setEngagementDistribution(prev => {
      let newDistribution = { ...prev };
      if (score >= 70) {
        newDistribution.focused += 1;
      } else if (score <= 30) {
        newDistribution.distracted += 1;
      } else {
        newDistribution.neutral += 1;
      }
      return newDistribution;
    });
  };

  const determineEngagementLevel = (score) => {
    if (score >= 70) {
      setEngagementLevel('highly engaged');
    } else if (score >= 50) {
      setEngagementLevel('moderately engaged');
    } else if (score >= 30) {
      setEngagementLevel('low engagement');
    } else {
      setEngagementLevel('disengaged');
    }
  };

  const updateFocusTrend = () => {
    if (focusHistory.length < 5) return;
    
    const recentScores = focusHistory.slice(-10);
    const avgScore = recentScores.reduce((sum, item) => sum + item.score, 0) / recentScores.length;
    const previousAvg = focusHistory.slice(-20, -10).reduce((sum, item) => sum + item.score, 0) / 10;
    
    let trend = 'stable';
    if (avgScore > previousAvg + 5) {
      trend = 'improving';
    } else if (avgScore < previousAvg - 5) {
      trend = 'declining';
    }
    
    setFocusTrend(prev => [...prev, { timestamp: Date.now(), trend }].slice(-20));
  };

  const loadSession = async () => {
    try {
      const res = await api.get(`/session-report/${sessionId}`);
      setQuestions(res.data.questions);
      setCurrentIndex(res.data.answers.length);
    } catch (error) {
      toast.error('Failed to load session');
      navigate('/');
    }
  };

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaRecorder.current = new MediaRecorder(stream);
      const chunks = [];
      mediaRecorder.current.ondataavailable = e => chunks.push(e.data);
      mediaRecorder.current.onstop = async () => {
        const blob = new Blob(chunks, { type: 'audio/wav' });
        const formData = new FormData();
        formData.append('session_id', sessionId);
        formData.append('question_index', currentIndex);
        formData.append('answer_text', answer || 'Voice recorded');
        formData.append('audio', blob, `answer.wav`);
        await api.post('/save-answer', formData);
        toast.success('Answer saved!');
        moveToNext();
      };
      mediaRecorder.current.start();
      setIsRecording(true);
      toast.success('Recording...');
    } catch (error) {
      toast.error('Microphone access denied');
    }
  };

  const stopRecording = () => {
    if (mediaRecorder.current && isRecording) {
      mediaRecorder.current.stop();
      mediaRecorder.current.stream.getTracks().forEach(t => t.stop());
      setIsRecording(false);
    }
  };

  const saveTextAnswer = async () => {
    if (!answer.trim()) {
      toast.error('Please provide an answer');
      return false;
    }
    const formData = new FormData();
    formData.append('session_id', sessionId);
    formData.append('question_index', currentIndex);
    formData.append('answer_text', answer);
    await api.post('/save-answer', formData);
    toast.success('Answer saved!');
    return true;
  };

  const moveToNext = () => {
    if (currentIndex + 1 < questions.length) {
      setCurrentIndex(currentIndex + 1);
      setAnswer('');
    } else {
      setCompleted(true);
      // Save analytics data before completing
      saveAnalyticsData();
      toast.success('Interview completed!');
      setTimeout(() => navigate(`/report/${sessionId}`), 1500);
    }
  };

  const saveAnalyticsData = async () => {
    try {
      await api.post('/save-analytics', {
        session_id: sessionId,
        focus_history: focusHistory,
        engagement_distribution: engagementDistribution,
        attention_metrics: attentionMetrics,
        focus_trend: focusTrend
      });
    } catch (error) {
      console.error('Error saving analytics:', error);
    }
  };

  const handleNext = async () => {
    if (isRecording) {
      stopRecording();
    } else {
      const saved = await saveTextAnswer();
      if (saved) moveToNext();
    }
  };

  // Calculate percentages for engagement distribution
  const totalReadings = engagementDistribution.focused + engagementDistribution.distracted + engagementDistribution.neutral;
  const focusedPercent = totalReadings > 0 ? (engagementDistribution.focused / totalReadings * 100).toFixed(1) : 0;
  const distractedPercent = totalReadings > 0 ? (engagementDistribution.distracted / totalReadings * 100).toFixed(1) : 0;
  const neutralPercent = totalReadings > 0 ? (engagementDistribution.neutral / totalReadings * 100).toFixed(1) : 0;

  // Get recent focus scores for trend chart
  const recentScores = focusHistory.slice(-20);

  if (completed) {
    return (
      <div className="interview-loading">
        <div className="loader"></div>
        <p>Interview completed! Generating report...</p>
      </div>
    );
  }

  return (
    <div className="interview">
      <div className="container">
        <div className="interview-header">
          <div className="header-content">
            <h2>Mock Assessment Session</h2>
            <div className="progress">Question {currentIndex + 1} of {questions.length}</div>
          </div>
          <button 
            className="analytics-toggle" 
            onClick={() => setShowAnalytics(!showAnalytics)}
          >
            {showAnalytics ? '📊 Hide Analytics' : '📈 Show Analytics'}
          </button>
        </div>
        
        <div className="interview-content">
          {/* Left Column - Video & Focus Meter */}
          <div className="video-monitor">
            <div className="video-wrapper">
              <video ref={videoRef} autoPlay playsInline muted className="video-feed" />
              <canvas ref={canvasRef} style={{ display: 'none' }} />
              <div className="focus-overlay">
                <div className="focus-ring" style={{ opacity: focusScore / 100 }}></div>
              </div>
            </div>
            <FocusMeter score={focusScore} />
            <div className={`focus-message ${getFocusMessageClass(focusScore)}`}>
              {getFocusMessage(focusScore)}
            </div>
          </div>
          
          {/* Right Column - Question & Answer */}
          <div className="question-section">
            <div className="question-card">
              <div className="question-counter">Question {currentIndex + 1}</div>
              <h3>Question:</h3>
              <p>{questions[currentIndex]}</p>
            </div>
            
            <div className="answer-section">
              <textarea
                value={answer}
                onChange={e => setAnswer(e.target.value)}
                placeholder="Type your answer..."
                rows="6"
                disabled={isRecording}
              />
              <div className="answer-actions">
                {!isRecording ? (
                  <button className="btn-secondary" onClick={startRecording}>
                    🎤 Record Answer
                  </button>
                ) : (
                  <button className="btn-danger recording" onClick={stopRecording}>
                    ⏹️ Stop Recording
                  </button>
                )}
                <button className="btn-primary" onClick={handleNext}>
                  {currentIndex + 1 === questions.length ? '🏁 Finish Interview' : 'Next Question →'}
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Analytics Section */}
        {showAnalytics && (
          <div className="analytics-section">
            <div className="analytics-header">
              <h3>📊 Real-Time Focus Analytics</h3>
              <div className={`trend-badge ${focusTrend[focusTrend.length - 1]?.trend || 'stable'}`}>
                {focusTrend[focusTrend.length - 1]?.trend === 'improving' ? '📈 Improving' : 
                 focusTrend[focusTrend.length - 1]?.trend === 'declining' ? '📉 Declining' : 
                 '➡️ Stable'}
              </div>
            </div>
            
            <div className="analytics-grid">
              {/* Focus Trend Chart */}
              <div className="analytics-card">
                <h4>Focus Trend (Last 20 Readings)</h4>
                <div className="trend-chart">
                  <svg viewBox="0 0 600 200" className="focus-trend-svg">
                    <defs>
                      <linearGradient id="focusGradient" x1="0%" y1="0%" x2="0%" y2="100%">
                        <stop offset="0%" stopColor="#00ffff" stopOpacity="0.3"/>
                        <stop offset="100%" stopColor="#00ffff" stopOpacity="0"/>
                      </linearGradient>
                    </defs>
                    <g className="chart-grid">
                      {[0, 1, 2, 3, 4].map(i => (
                        <line
                          key={i}
                          x1="0"
                          y1={i * 50}
                          x2="600"
                          y2={i * 50}
                          stroke="rgba(0, 255, 255, 0.1)"
                          strokeWidth="1"
                        />
                      ))}
                    </g>
                    <polyline
                      className="focus-trend-line"
                      fill="none"
                      stroke="#00ffff"
                      strokeWidth="3"
                      points={recentScores.map((item, index) => 
                        `${index * (600 / recentScores.length)},${200 - (item.score / 100 * 200)}`
                      ).join(' ')}
                    />
                    <polygon
                      className="focus-trend-area"
                      fill="url(#focusGradient)"
                      points={`0,200 ${recentScores.map((item, index) => 
                        `${index * (600 / recentScores.length)},${200 - (item.score / 100 * 200)}`
                      ).join(' ')} ${recentScores.length > 0 ? `${(recentScores.length - 1) * (600 / recentScores.length)},200` : '0,200'}`}
                    />
                    <g className="chart-labels">
                      <text x="10" y="20" fill="rgba(255,255,255,0.6)" fontSize="10">100%</text>
                      <text x="10" y="70" fill="rgba(255,255,255,0.6)" fontSize="10">75%</text>
                      <text x="10" y="120" fill="rgba(255,255,255,0.6)" fontSize="10">50%</text>
                      <text x="10" y="170" fill="rgba(255,255,255,0.6)" fontSize="10">25%</text>
                      <text x="10" y="195" fill="rgba(255,255,255,0.6)" fontSize="10">0%</text>
                    </g>
                  </svg>
                </div>
              </div>
              
              {/* Engagement Distribution */}
              <div className="analytics-card">
                <h4>Engagement Distribution</h4>
                <div className="distribution-chart">
                  <div className="distribution-bars">
                    <div className="distribution-item">
                      <div className="distribution-label">
                        <span className="dot focused"></span>
                        <span>Focused</span>
                        <span className="percentage">{focusedPercent}%</span>
                      </div>
                      <div className="distribution-bar">
                        <div 
                          className="bar-fill focused" 
                          style={{ width: `${focusedPercent}%` }}
                        ></div>
                      </div>
                    </div>
                    <div className="distribution-item">
                      <div className="distribution-label">
                        <span className="dot neutral"></span>
                        <span>Neutral</span>
                        <span className="percentage">{neutralPercent}%</span>
                      </div>
                      <div className="distribution-bar">
                        <div 
                          className="bar-fill neutral" 
                          style={{ width: `${neutralPercent}%` }}
                        ></div>
                      </div>
                    </div>
                    <div className="distribution-item">
                      <div className="distribution-label">
                        <span className="dot distracted"></span>
                        <span>Distracted</span>
                        <span className="percentage">{distractedPercent}%</span>
                      </div>
                      <div className="distribution-bar">
                        <div 
                          className="bar-fill distracted" 
                          style={{ width: `${distractedPercent}%` }}
                        ></div>
                      </div>
                    </div>
                  </div>
                  
                  {/* Donut Chart Alternative */}
                  <div className="donut-chart">
                    <svg viewBox="0 0 100 100" className="donut-svg">
                      <circle cx="50" cy="50" r="40" fill="none" stroke="rgba(255,255,255,0.1)" strokeWidth="15"/>
                      <circle 
                        cx="50" cy="50" r="40" 
                        fill="none" 
                        stroke="#00ff88" 
                        strokeWidth="15"
                        strokeDasharray={`${focusedPercent * 2.51} ${360 - focusedPercent * 2.51}`}
                        strokeDashoffset="0"
                        transform="rotate(-90 50 50)"
                        className="donut-segment focused"
                      />
                      <circle 
                        cx="50" cy="50" r="40" 
                        fill="none" 
                        stroke="#ffaa00" 
                        strokeWidth="15"
                        strokeDasharray={`${neutralPercent * 2.51} ${360 - neutralPercent * 2.51}`}
                        strokeDashoffset={`-${focusedPercent * 2.51}`}
                        transform="rotate(-90 50 50)"
                        className="donut-segment neutral"
                      />
                      <circle 
                        cx="50" cy="50" r="40" 
                        fill="none" 
                        stroke="#ff4444" 
                        strokeWidth="15"
                        strokeDasharray={`${distractedPercent * 2.51} ${360 - distractedPercent * 2.51}`}
                        strokeDashoffset={`-${(focusedPercent + neutralPercent) * 2.51}`}
                        transform="rotate(-90 50 50)"
                        className="donut-segment distracted"
                      />
                    </svg>
                  </div>
                </div>
              </div>
              
              {/* Engagement Level Card */}
              <div className="analytics-card">
                <h4>Current Engagement</h4>
                <div className={`engagement-level ${engagementLevel.replace(' ', '-')}`}>
                  <div className="engagement-icon">
                    {engagementLevel === 'highly engaged' && '🔥'}
                    {engagementLevel === 'moderately engaged' && '👍'}
                    {engagementLevel === 'low engagement' && '⚠️'}
                    {engagementLevel === 'disengaged' && '😴'}
                  </div>
                  <div className="engagement-text">
                    <div className="engagement-title">
                      {engagementLevel === 'highly engaged' && 'Highly Engaged'}
                      {engagementLevel === 'moderately engaged' && 'Moderately Engaged'}
                      {engagementLevel === 'low engagement' && 'Low Engagement'}
                      {engagementLevel === 'disengaged' && 'Disengaged'}
                    </div>
                    <div className="engagement-description">
                      {engagementLevel === 'highly engaged' && 'Excellent focus! Keep up the great work!'}
                      {engagementLevel === 'moderately engaged' && 'Good focus, maintain your attention.'}
                      {engagementLevel === 'low engagement' && 'Try to improve eye contact and posture.'}
                      {engagementLevel === 'disengaged' && 'Please refocus on the camera.'}
                    </div>
                  </div>
                </div>
                <div className="focus-tips">
                  <h4>💡 Focus Tips</h4>
                  <ul>
                    <li>Maintain eye contact with the camera</li>
                    <li>Sit up straight with good posture</li>
                    <li>Avoid looking away from the screen</li>
                    <li>Speak clearly and confidently</li>
                  </ul>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

// Helper functions
const getFocusMessageClass = (score) => {
  if (score >= 80) return 'excellent';
  if (score >= 60) return 'good';
  if (score >= 40) return 'fair';
  return 'low';
};

const getFocusMessage = (score) => {
  if (score >= 80) return '🌟 Excellent Focus! Keep it up!';
  if (score >= 60) return '👍 Good Focus! Stay engaged!';
  if (score >= 40) return '📊 Fair Focus - Try to maintain eye contact';
  if (score > 0) return '⚠️ Low Focus - Please look at the camera';
  return '🎥 Initializing focus tracking...';
};

export default Interview;