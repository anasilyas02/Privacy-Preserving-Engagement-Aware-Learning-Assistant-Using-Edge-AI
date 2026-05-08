import React, { useRef, useEffect, useState } from 'react';
import './VideoCapture.css';

const VideoCapture = ({ onFrame, isActive }) => {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const [stream, setStream] = useState(null);
  const [error, setError] = useState(null);
  const [fps, setFps] = useState(0);
  const [cameraActive, setCameraActive] = useState(false);
  const [devices, setDevices] = useState([]);
  const [selectedDevice, setSelectedDevice] = useState('');
  
  const frameCountRef = useRef(0);
  const lastTimeRef = useRef(Date.now());
  const animationRef = useRef(null);

  // Get available cameras
  useEffect(() => {
    const getDevices = async () => {
      try {
        const devices = await navigator.mediaDevices.enumerateDevices();
        const videoDevices = devices.filter(device => device.kind === 'videoinput');
        setDevices(videoDevices);
        if (videoDevices.length > 0) {
          setSelectedDevice(videoDevices[0].deviceId);
        }
      } catch (err) {
        console.error('Error getting devices:', err);
      }
    };
    
    getDevices();
  }, []);

  // Start/stop camera based on isActive prop
  useEffect(() => {
    if (isActive) {
      startCamera();
    } else {
      stopCamera();
    }
    
    return () => {
      stopCamera();
      if (animationRef.current) {
        cancelAnimationFrame(animationRef.current);
      }
    };
  }, [isActive, selectedDevice]);

  const startCamera = async () => {
    try {
      // Stop any existing stream
      if (stream) {
        stopCamera();
      }

      const constraints = {
        video: {
          width: { ideal: 1280, max: 1920 },
          height: { ideal: 720, max: 1080 },
          frameRate: { ideal: 30, max: 60 },
          deviceId: selectedDevice ? { exact: selectedDevice } : undefined
        },
        audio: false // We don't need audio for video capture
      };

      console.log('Requesting camera with constraints:', constraints);
      const mediaStream = await navigator.mediaDevices.getUserMedia(constraints);
      
      setStream(mediaStream);
      setError(null);
      
      if (videoRef.current) {
        videoRef.current.srcObject = mediaStream;
        videoRef.current.onloadedmetadata = () => {
          videoRef.current.play()
            .then(() => {
              console.log('Camera started successfully');
              setCameraActive(true);
              // Start processing frames
              animationRef.current = requestAnimationFrame(processFrame);
            })
            .catch(err => {
              console.error('Error playing video:', err);
              setError('Failed to play video stream');
            });
        };
      }
    } catch (err) {
      console.error('Error accessing camera:', err);
      setCameraActive(false);
      
      if (err.name === 'NotAllowedError') {
        setError('Camera access denied. Please allow camera permissions.');
      } else if (err.name === 'NotFoundError') {
        setError('No camera found on this device.');
      } else if (err.name === 'NotReadableError') {
        setError('Camera is already in use by another application.');
      } else {
        setError(`Camera error: ${err.message}`);
      }
    }
  };

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach(track => {
        track.stop();
        console.log(`Stopped track: ${track.kind}`);
      });
      setStream(null);
    }
    
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    
    setCameraActive(false);
    
    if (animationRef.current) {
      cancelAnimationFrame(animationRef.current);
      animationRef.current = null;
    }
  };

  const processFrame = () => {
    if (!videoRef.current || !canvasRef.current || !cameraActive) return;

    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');

    // Check if video has valid dimensions
    if (video.videoWidth === 0 || video.videoHeight === 0) {
      animationRef.current = requestAnimationFrame(processFrame);
      return;
    }

    // Set canvas dimensions to match video
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;

    // Draw video frame to canvas
    ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

    // Get frame data as base64
    const frameData = canvas.toDataURL('image/jpeg', 0.8);

    // Calculate FPS
    frameCountRef.current++;
    const now = Date.now();
    const delta = now - lastTimeRef.current;
    
    if (delta >= 1000) {
      setFps(Math.round((frameCountRef.current * 1000) / delta));
      frameCountRef.current = 0;
      lastTimeRef.current = now;
    }

    // Send frame to parent component
    if (onFrame) {
      onFrame({
        video: video,
        canvas: canvas,
        imageData: frameData,
        timestamp: now,
        width: canvas.width,
        height: canvas.height
      });
    }

    // Continue processing
    animationRef.current = requestAnimationFrame(processFrame);
  };

  const handleDeviceChange = (event) => {
    setSelectedDevice(event.target.value);
    if (isActive) {
      // Restart camera with new device
      stopCamera();
      setTimeout(() => startCamera(), 100);
    }
  };

  const retryCamera = () => {
    setError(null);
    startCamera();
  };

  return (
    <div className="video-capture-container">
      {error && (
        <div className="camera-error">
          <div className="error-icon">📷</div>
          <div className="error-message">{error}</div>
          <button onClick={retryCamera} className="retry-button">
            🔄 Retry Camera
          </button>
        </div>
      )}
      
      {devices.length > 1 && (
        <div className="camera-selector">
          <select 
            value={selectedDevice} 
            onChange={handleDeviceChange}
            className="camera-select"
            disabled={!isActive}
          >
            {devices.map(device => (
              <option key={device.deviceId} value={device.deviceId}>
                {device.label || `Camera ${device.deviceId.slice(0, 5)}...`}
              </option>
            ))}
          </select>
        </div>
      )}
      
      <div className="video-wrapper">
        <video
          ref={videoRef}
          className="video-element"
          playsInline
          muted
          autoPlay
        />
        <canvas
          ref={canvasRef}
          className="canvas-element"
          style={{ display: 'none' }}
        />
        
        {!cameraActive && !error && (
          <div className="video-placeholder">
            <div className="placeholder-content">
              <div className="placeholder-icon">📷</div>
              <div className="placeholder-text">
                {isActive ? 'Starting camera...' : 'Camera inactive'}
              </div>
              {!isActive && (
                <div className="placeholder-hint">
                  Click "Start Session" to activate camera
                </div>
              )}
            </div>
          </div>
        )}
        
        {cameraActive && (
          <div className="video-overlay">
            <div className="fps-counter">
              <span className="fps-dot">●</span>
              {fps} FPS
            </div>
            <div className="recording-indicator">
              <span className="recording-dot">●</span>
              LIVE
            </div>
            <div className="resolution-badge">
              {videoRef.current?.videoWidth || 0}x{videoRef.current?.videoHeight || 0}
            </div>
          </div>
        )}
      </div>
      
      <div className="camera-status">
        <div className={`status-light ${cameraActive ? 'active' : 'inactive'}`}></div>
        <span className="status-text">
          {cameraActive ? 'Camera Active' : error ? 'Error' : 'Camera Ready'}
        </span>
      </div>
    </div>
  );
};

export default VideoCapture;