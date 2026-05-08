import React, { useEffect, useState } from 'react';
import './WarningPopup.css';

const WarningPopup = ({ message, type = 'info', duration = 5000, onClose }) => {
  const [visible, setVisible] = useState(true);
  const [progress, setProgress] = useState(100);

  useEffect(() => {
    const interval = 50; // Update every 50ms
    const steps = duration / interval;
    const decrement = 100 / steps;

    const timer = setInterval(() => {
      setProgress((prev) => {
        if (prev <= 0) {
          clearInterval(timer);
          setVisible(false);
          if (onClose) onClose();
          return 0;
        }
        return prev - decrement;
      });
    }, interval);

    return () => clearInterval(timer);
  }, [duration, onClose]);

  if (!visible) return null;

  const getIcon = () => {
    switch (type) {
      case 'distraction':
        return '⚠️';
      case 'fatigue':
        return '😴';
      case 'success':
        return '✅';
      default:
        return 'ℹ️';
    }
  };

  const getTitle = () => {
    switch (type) {
      case 'distraction':
        return 'Distraction Detected';
      case 'fatigue':
        return 'Fatigue Warning';
      case 'success':
        return 'Good Job';
      default:
        return 'Information';
    }
  };

  return (
    <div className={`warning-popup ${type}`}>
      <div className="warning-content">
        <div className="warning-icon">{getIcon()}</div>
        <div className="warning-text">
          <div className="warning-title">{getTitle()}</div>
          <div className="warning-message">{message}</div>
        </div>
        <button className="warning-close" onClick={() => setVisible(false)}>
          ×
        </button>
      </div>
      <div className="warning-progress">
        <div
          className="warning-progress-bar"
          style={{ width: `${progress}%` }}
        />
      </div>
    </div>
  );
};

export default WarningPopup;