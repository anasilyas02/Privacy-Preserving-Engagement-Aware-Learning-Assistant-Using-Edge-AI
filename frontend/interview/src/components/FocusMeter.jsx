import React from 'react';
import './FocusMeter.css';

const FocusMeter = ({ score = 0 }) => {
  const radius = 70;
  const circumference = 2 * Math.PI * radius;
  const progress = (score / 100) * circumference;
  
  const getColor = () => {
    if (score >= 80) return '#4caf50';
    if (score >= 60) return '#8bc34a';
    if (score >= 40) return '#ffc107';
    if (score >= 20) return '#ff9800';
    return '#f44336';
  };
  
  return (
    <div className="focus-meter">
      <svg width="160" height="160">
        <circle cx="80" cy="80" r={radius} fill="none" stroke="#e0e0e0" strokeWidth="8" />
        <circle
          cx="80" cy="80" r={radius} fill="none" stroke={getColor()}
          strokeWidth="8" strokeDasharray={circumference}
          strokeDashoffset={circumference - progress} strokeLinecap="round"
          style={{ transition: 'stroke-dashoffset 0.3s ease' }}
        />
        <text x="80" y="90" textAnchor="middle" fontSize="24" fontWeight="bold" fill={getColor()}>
          {Math.round(score)}%
        </text>
      </svg>
    </div>
  );
};

export default FocusMeter;