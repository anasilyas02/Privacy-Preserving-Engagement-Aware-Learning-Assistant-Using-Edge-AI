import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import toast from 'react-hot-toast';
import './ReportView.css';

const API_BASE = 'http://localhost:5000/api';
const api = axios.create({ baseURL: API_BASE });

const ReportView = () => {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [report, setReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(null);

  useEffect(() => {
    fetchReport();
  }, [sessionId]);

  const fetchReport = async () => {
    try {
      const res = await api.get(`/session-report/${sessionId}`);
      setReport(res.data);
    } catch (error) {
      toast.error('Failed to load report');
      console.error(error);
    } finally {
      setLoading(false);
    }
  };

  const exportReport = async (format) => {
    setExporting(format);
    try {
      const response = await api.get(`/export-report/${sessionId}/${format}`, {
        responseType: 'blob'
      });

      // Create download link
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      
      // Set filename with format
      let filename = `interview_report_${sessionId}.${format}`;
      
      // For PDF, still use .html extension since we're using HTML with print capability
      if (format === 'pdf') {
        filename = `interview_report_${sessionId}.html`;
      }
      
      link.setAttribute('download', filename);
      
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      
      toast.success(`Report exported as ${format.toUpperCase()}`);
    } catch (error) {
      console.error('Export error:', error);
      toast.error(`Failed to export as ${format.toUpperCase()}`);
    } finally {
      setExporting(null);
    }
  };

  const getTrendIcon = (trend) => {
    if (trend === 'improving') return '📈';
    if (trend === 'declining') return '📉';
    return '📊';
  };

  const getTrendClass = (trend) => {
    if (trend === 'improving') return 'trend-improving';
    if (trend === 'declining') return 'trend-declining';
    return 'trend-stable';
  };

  if (loading) {
    return (
      <div className="report-loading">
        <div className="loader"></div>
        <p>Loading report...</p>
      </div>
    );
  }

  if (!report) {
    return (
      <div className="report-error">
        <h2>Report Not Found</h2>
        <button onClick={() => navigate('/')} className="btn-primary">
          Back to Dashboard
        </button>
      </div>
    );
  }

  const duration = Math.round(report.duration_seconds / 60);
  const avgFocus = Math.round(report.average_focus_score);
  const focusScores = report.focus_data.map(d => d.focus_score);
  const maxFocus = focusScores.length > 0 ? Math.max(...focusScores) : 0;
  const minFocus = focusScores.length > 0 ? Math.min(...focusScores) : 0;

  return (
    <div className="report-container">
      <div className="report-header">
        <h1>🎯 Interview Performance Report</h1>
        <p className="session-info">Session ID: {report.session_id}</p>
        <p className="session-info">Date: {new Date(report.end_time).toLocaleString()}</p>
      </div>

      {/* Export Buttons */}
      <div className="export-buttons">
        <button 
          onClick={() => exportReport('html')} 
          className="export-btn html"
          disabled={exporting === 'html'}
        >
          {exporting === 'html' ? '⏳ Exporting...' : '📄 Download Full Report'}
        </button>
        <button 
          onClick={() => exportReport('json')} 
          className="export-btn json"
          disabled={exporting === 'json'}
        >
          {exporting === 'json' ? '⏳ Exporting...' : '📊 JSON Data'}
        </button>
        <button 
          onClick={() => exportReport('csv')} 
          className="export-btn csv"
          disabled={exporting === 'csv'}
        >
          {exporting === 'csv' ? '⏳ Exporting...' : '📈 CSV Data'}
        </button>
        <button 
          onClick={() => exportReport('txt')} 
          className="export-btn txt"
          disabled={exporting === 'txt'}
        >
          {exporting === 'txt' ? '⏳ Exporting...' : '📝 Text Report'}
        </button>
        <button 
          onClick={() => navigate('/')} 
          className="export-btn home"
        >
          🏠 Home
        </button>
      </div>

      {/* Summary Cards */}
      <div className="summary-cards">
        <div className="summary-card">
          <div className="card-icon">⏱️</div>
          <div className="card-value">{duration} min</div>
          <div className="card-label">Duration</div>
        </div>
        <div className="summary-card">
          <div className="card-icon">📝</div>
          <div className="card-value">{report.questions_answered}/{report.total_questions}</div>
          <div className="card-label">Questions</div>
        </div>
        <div className="summary-card">
          <div className="card-icon">🎯</div>
          <div className="card-value">{avgFocus}%</div>
          <div className="card-label">Avg Focus</div>
        </div>
        <div className="summary-card">
          <div className="card-icon">{getTrendIcon(report.focus_trend)}</div>
          <div className={`card-value ${getTrendClass(report.focus_trend)}`}>
            {report.focus_trend.toUpperCase()}
          </div>
          <div className="card-label">Trend</div>
        </div>
      </div>

      {/* Additional Stats */}
      <div className="stats-row">
        <div className="stats-card">
          <div className="stats-icon">⬆️</div>
          <div className="stats-value">{maxFocus}%</div>
          <div className="stats-label">Peak Focus</div>
        </div>
        <div className="stats-card">
          <div className="stats-icon">⬇️</div>
          <div className="stats-value">{minFocus}%</div>
          <div className="stats-label">Lowest Focus</div>
        </div>
        <div className="stats-card">
          <div className="stats-icon">📊</div>
          <div className="stats-value">{report.focus_data.length}</div>
          <div className="stats-label">Data Points</div>
        </div>
        <div className="stats-card">
          <div className="stats-icon">🎤</div>
          <div className="stats-value">{report.answers.filter(a => a.answer).length}</div>
          <div className="stats-label">Text Answers</div>
        </div>
      </div>

      {/* Performance Details */}
      <div className="performance-section">
        <h2>📊 Performance Analysis</h2>
        <div className="performance-metrics">
          <div className="metric">
            <span className="metric-label">Focus Range:</span>
            <span className="metric-value">
              {report.focus_data.length > 0 
                ? `${minFocus}% - ${maxFocus}%`
                : 'N/A'}
            </span>
          </div>
          <div className="metric">
            <span className="metric-label">Data Points:</span>
            <span className="metric-value">{report.focus_data.length}</span>
          </div>
          <div className="metric">
            <span className="metric-label">Focus Trend:</span>
            <span className="metric-value trend-{report.focus_trend}">
              {report.focus_trend.toUpperCase()}
            </span>
          </div>
        </div>
      </div>

      {/* Questions and Answers */}
      <div className="qa-section">
        <h2>📋 Questions & Answers</h2>
        <div className="answers-list">
          {report.answers.map((answer, index) => (
            <div key={index} className="answer-card">
              <div className="question-number">Question {index + 1}</div>
              <div className="question-text">{answer.question}</div>
              <div className="answer-text">
                <strong>Your Answer:</strong> {answer.answer || '🎤 Voice response recorded'}
              </div>
              <div className="answer-time">
                <small>Answered at: {new Date(answer.timestamp).toLocaleString()}</small>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Focus Timeline */}
      {report.focus_data.length > 0 && (
        <div className="timeline-section">
          <h2>📈 Focus Timeline</h2>
          <div className="timeline">
            {report.focus_data.slice(-15).map((data, idx) => (
              <div key={idx} className="timeline-item">
                <div className="timeline-time">
                  {new Date(data.timestamp).toLocaleTimeString()}
                </div>
                <div className="timeline-bar-container">
                  <div 
                    className="timeline-bar" 
                    style={{ 
                      width: `${data.focus_score}%`,
                      background: data.focus_score >= 70 ? '#4caf50' : 
                                 data.focus_score >= 40 ? '#ff9800' : '#f44336'
                    }}
                  >
                    {data.focus_score > 25 && `${data.focus_score}%`}
                  </div>
                </div>
                <div className="timeline-score">{data.focus_score}%</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Feedback */}
      <div className="feedback-section">
        <h2>💡 Performance Feedback</h2>
        <div className="feedback-card">
          {avgFocus >= 80 && (
            <div className="feedback good">
              <div className="feedback-icon">🌟</div>
              <div className="feedback-text">
                <strong>Excellent Performance!</strong>
                <p>Your focus was consistently high throughout the interview. Great job maintaining eye contact and staying engaged! Your preparation and attention to detail are impressive.</p>
              </div>
            </div>
          )}
          {avgFocus >= 60 && avgFocus < 80 && (
            <div className="feedback good">
              <div className="feedback-icon">👍</div>
              <div className="feedback-text">
                <strong>Good Performance!</strong>
                <p>You maintained good focus for most of the interview. Your answers were well-structured. Try to stay even more engaged to achieve excellent scores. Practice maintaining eye contact with the camera.</p>
              </div>
            </div>
          )}
          {avgFocus >= 40 && avgFocus < 60 && (
            <div className="feedback fair">
              <div className="feedback-icon">📊</div>
              <div className="feedback-text">
                <strong>Fair Performance</strong>
                <p>Your focus was inconsistent during the interview. Work on maintaining better eye contact and reducing distractions. Consider practicing in a quiet environment with good lighting. Your answers show potential - keep improving!</p>
              </div>
            </div>
          )}
          {avgFocus < 40 && (
            <div className="feedback poor">
              <div className="feedback-icon">⚠️</div>
              <div className="feedback-text">
                <strong>Focus Needs Improvement</strong>
                <p>Your focus was low during this session. Here are some tips to improve:</p>
                <ul style={{ marginTop: '10px', paddingLeft: '20px' }}>
                  <li>Practice in a quiet, well-lit room</li>
                  <li>Sit at the right distance from the camera</li>
                  <li>Maintain eye contact with the camera lens</li>
                  <li>Take deep breaths to stay calm and focused</li>
                  <li>Review your answers to identify areas for improvement</li>
                </ul>
              </div>
            </div>
          )}
          {report.focus_trend === 'improving' && (
            <div className="feedback-trend good">
              📈 Great! Your focus was improving throughout the interview!
            </div>
          )}
          {report.focus_trend === 'declining' && (
            <div className="feedback-trend poor">
              📉 Your focus declined towards the end. Consider taking breaks between questions.
            </div>
          )}
          {report.focus_trend === 'stable' && report.focus_data.length > 0 && (
            <div className="feedback-trend stable">
              📊 Your focus remained stable throughout the interview. Try to increase your focus level for better performance.
            </div>
          )}
        </div>
      </div>

      <div className="report-footer">
        <p>🤖 Generated by Academic AI Learning Assistant Platform</p>
        <p>🔒 All data processed locally on your device - Your privacy is preserved</p>
        <p>📅 Report generated on {new Date().toLocaleString()}</p>
      </div>
    </div>
  );
};

export default ReportView;