import React, { useState, useEffect, useRef } from 'react';
import './InterviewPanel.css';

const InterviewPanel = ({ questions, onAnswer, isActive, interviewComplete }) => {
  const [currentQuestion, setCurrentQuestion] = useState(0);
  const [answers, setAnswers] = useState([]);
  const [timeRemaining, setTimeRemaining] = useState(180); // 3 minutes per question
  const [isRecording, setIsRecording] = useState(false);
  const [answerText, setAnswerText] = useState('');
  const [recordingTime, setRecordingTime] = useState(0);
  const [audioUrl, setAudioUrl] = useState(null);
  const [recordingStatus, setRecordingStatus] = useState(''); // '', 'recording', 'paused', 'stopped'
  
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const timerRef = useRef(null);
  const recordingTimerRef = useRef(null);
  const streamRef = useRef(null);

  useEffect(() => {
    if (isActive && !interviewComplete) {
      startTimer();
    }
    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
      if (recordingTimerRef.current) clearInterval(recordingTimerRef.current);
      stopRecording(); // Clean up recording on unmount
    };
  }, [isActive, currentQuestion, interviewComplete]);

  const startTimer = () => {
    if (timerRef.current) clearInterval(timerRef.current);
    setTimeRemaining(180);
    
    timerRef.current = setInterval(() => {
      setTimeRemaining(prev => {
        if (prev <= 1) {
          handleSubmitAnswer();
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  };

  const startRecording = async () => {
    try {
      // Request microphone permission
      const stream = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          sampleRate: 44100
        } 
      });
      
      streamRef.current = stream;
      
      // Create media recorder
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: 'audio/webm' // More compatible format
      });
      
      mediaRecorderRef.current = mediaRecorder;
      audioChunksRef.current = [];

      // Handle data available event
      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      // Handle recording stop
      mediaRecorder.onstop = () => {
        const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
        const url = URL.createObjectURL(audioBlob);
        setAudioUrl(url);
        
        // You can also convert to different formats if needed
        console.log('Audio recorded:', {
          blob: audioBlob,
          size: audioBlob.size,
          type: audioBlob.type,
          chunks: audioChunksRef.current.length
        });

        // Stop all tracks
        if (streamRef.current) {
          streamRef.current.getTracks().forEach(track => track.stop());
        }
        
        setRecordingStatus('stopped');
      };

      // Start recording
      mediaRecorder.start(1000); // Collect data in 1-second chunks
      setIsRecording(true);
      setRecordingStatus('recording');
      setRecordingTime(0);
      
      // Start recording timer
      recordingTimerRef.current = setInterval(() => {
        setRecordingTime(prev => prev + 1);
      }, 1000);

      console.log('Recording started');
      
    } catch (error) {
      console.error('Error accessing microphone:', error);
      alert('Could not access microphone. Please check permissions and try again.');
    }
  };

  const pauseRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      if (mediaRecorderRef.current.state === 'recording') {
        mediaRecorderRef.current.pause();
        setRecordingStatus('paused');
        if (recordingTimerRef.current) {
          clearInterval(recordingTimerRef.current);
        }
      }
    }
  };

  const resumeRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      if (mediaRecorderRef.current.state === 'paused') {
        mediaRecorderRef.current.resume();
        setRecordingStatus('recording');
        recordingTimerRef.current = setInterval(() => {
          setRecordingTime(prev => prev + 1);
        }, 1000);
      }
    }
  };

  const stopRecording = () => {
    if (mediaRecorderRef.current && isRecording) {
      try {
        mediaRecorderRef.current.stop();
        setIsRecording(false);
        setRecordingStatus('stopped');
        
        if (recordingTimerRef.current) {
          clearInterval(recordingTimerRef.current);
        }
        
        // Stop all tracks
        if (streamRef.current) {
          streamRef.current.getTracks().forEach(track => track.stop());
        }
        
        console.log('Recording stopped');
      } catch (error) {
        console.error('Error stopping recording:', error);
      }
    }
  };

  const clearRecording = () => {
    setAudioUrl(null);
    setRecordingStatus('');
    setRecordingTime(0);
    audioChunksRef.current = [];
    if (audioUrl) {
      URL.revokeObjectURL(audioUrl);
    }
  };

  const handleVoiceSubmit = () => {
    if (audioChunksRef.current.length > 0) {
      // Convert audio to text using Web Speech API (optional)
      // For now, we'll just use the recorded audio
      
      // Create audio blob
      const audioBlob = new Blob(audioChunksRef.current, { type: 'audio/webm' });
      
      // Here you could send the audio to a speech-to-text service
      // For demonstration, we'll simulate transcription
      simulateTranscription();
    } else {
      alert('No recording found. Please record your answer first.');
    }
  };

  const simulateTranscription = () => {
    // This simulates speech-to-text conversion
    // In a real app, you'd send the audio to a service like Google Speech-to-Text
    setAnswerText(prev => {
      if (prev) {
        return prev + '\n[Voice recording transcribed: ' + formatTime(recordingTime) + ']';
      } else {
        return '[Voice recording: ' + formatTime(recordingTime) + ']';
      }
    });
    
    // Keep the audio for reference
    alert('Voice recording saved! You can continue typing or submit your answer.');
  };

  const handleSubmitAnswer = () => {
    if (answerText.trim() || audioChunksRef.current.length > 0) {
      // Stop recording if active
      if (isRecording) {
        stopRecording();
      }

      // Prepare audio data
      let audioData = null;
      if (audioChunksRef.current.length > 0) {
        audioData = {
          blob: new Blob(audioChunksRef.current, { type: 'audio/webm' }),
          duration: recordingTime,
          url: audioUrl
        };
      }

      // Save answer
      const newAnswers = [...answers];
      newAnswers[currentQuestion] = {
        text: answerText,
        audio: audioData,
        timestamp: new Date().toISOString()
      };
      setAnswers(newAnswers);
      
      // Notify parent
      onAnswer(currentQuestion, answerText, audioData);

      // Clear input and recording
      setAnswerText('');
      clearRecording();

      // Move to next question if not last
      if (currentQuestion < questions.length - 1) {
        setCurrentQuestion(prev => prev + 1);
        setTimeRemaining(180);
      }
    } else {
      alert('Please provide an answer (text or voice) before submitting.');
    }
  };

  const handleNext = () => {
    if (currentQuestion < questions.length - 1) {
      // Save current answer if exists
      if (answerText.trim() || audioChunksRef.current.length > 0) {
        const newAnswers = [...answers];
        newAnswers[currentQuestion] = {
          text: answerText,
          audio: audioChunksRef.current.length > 0 ? {
            blob: new Blob(audioChunksRef.current, { type: 'audio/webm' }),
            duration: recordingTime,
            url: audioUrl
          } : null,
          timestamp: new Date().toISOString()
        };
        setAnswers(newAnswers);
      }
      
      setCurrentQuestion(prev => prev + 1);
      setAnswerText(answers[currentQuestion + 1]?.text || '');
      setTimeRemaining(180);
      clearRecording();
    }
  };

  const handlePrevious = () => {
    if (currentQuestion > 0) {
      // Save current answer
      if (answerText.trim() || audioChunksRef.current.length > 0) {
        const newAnswers = [...answers];
        newAnswers[currentQuestion] = {
          text: answerText,
          audio: audioChunksRef.current.length > 0 ? {
            blob: new Blob(audioChunksRef.current, { type: 'audio/webm' }),
            duration: recordingTime,
            url: audioUrl
          } : null,
          timestamp: new Date().toISOString()
        };
        setAnswers(newAnswers);
      }
      
      setCurrentQuestion(prev => prev - 1);
      setAnswerText(answers[currentQuestion - 1]?.text || '');
      setTimeRemaining(180);
      clearRecording();
    }
  };

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs.toString().padStart(2, '0')}`;
  };

  if (interviewComplete) {
    return (
      <div className="interview-complete">
        <h2>🎉 Interview Complete!</h2>
        <p>Thank you for completing the mock interview.</p>
        <p>Click the "View Complete Report" button to see your detailed performance analysis.</p>
      </div>
    );
  }

  return (
    <div className="interview-panel">
      <div className="panel-header">
        <h3>Question {currentQuestion + 1} of {questions.length}</h3>
        <div className="timer-container">
          <span className="timer-icon">⏱️</span>
          <span className={`timer-value ${timeRemaining < 30 ? 'urgent' : ''}`}>
            {formatTime(timeRemaining)}
          </span>
        </div>
      </div>

      <div className="progress-indicator">
        <div 
          className="progress-bar" 
          style={{ width: `${((currentQuestion + 1) / questions.length) * 100}%` }}
        />
      </div>

      <div className="question-card">
        <div className="question-category">
          {questions[currentQuestion]?.category || 'General'}
        </div>
        <div className="question-text">
          {questions[currentQuestion]?.text || 'Question not available'}
        </div>
        <div className="question-tips">
          <strong>Tips:</strong>
          <ul>
            {questions[currentQuestion]?.tips?.map((tip, index) => (
              <li key={index}>{tip}</li>
            )) || <li>Provide a clear and concise answer</li>}
          </ul>
        </div>
      </div>

      <div className="answer-section">
        <textarea
          className="answer-input"
          placeholder="Type your answer here... (or use voice recording below)"
          value={answerText}
          onChange={(e) => setAnswerText(e.target.value)}
          disabled={!isActive}
          rows={6}
        />

        <div className="voice-controls">
          {!isRecording && recordingStatus !== 'paused' && (
            <button
              className="voice-btn start"
              onClick={startRecording}
              disabled={!isActive}
            >
              🎤 Start Voice Recording
            </button>
          )}

          {isRecording && recordingStatus === 'recording' && (
            <>
              <button
                className="voice-btn pause"
                onClick={pauseRecording}
              >
                ⏸️ Pause
              </button>
              <button
                className="voice-btn stop"
                onClick={stopRecording}
              >
                ⏹️ Stop
              </button>
            </>
          )}

          {recordingStatus === 'paused' && (
            <>
              <button
                className="voice-btn resume"
                onClick={resumeRecording}
              >
                ▶️ Resume
              </button>
              <button
                className="voice-btn stop"
                onClick={stopRecording}
              >
                ⏹️ Stop
              </button>
            </>
          )}

          {recordingStatus === 'stopped' && audioUrl && (
            <>
              <button
                className="voice-btn play"
                onClick={() => {
                  const audio = new Audio(audioUrl);
                  audio.play();
                }}
              >
                ▶️ Play Recording
              </button>
              <button
                className="voice-btn clear"
                onClick={clearRecording}
              >
                🗑️ Clear
              </button>
              <button
                className="voice-btn transcribe"
                onClick={handleVoiceSubmit}
              >
                📝 Use Recording
              </button>
            </>
          )}
        </div>

        {isRecording && (
          <div className="recording-indicator">
            <span className="recording-dot">●</span>
            <span className="recording-time">Recording: {formatTime(recordingTime)}</span>
          </div>
        )}

        {audioUrl && recordingStatus === 'stopped' && (
          <div className="audio-preview">
            <audio controls src={audioUrl} className="audio-player" />
            <span className="audio-info">
              Recording saved ({formatTime(recordingTime)})
            </span>
          </div>
        )}

        <button
          className="submit-btn"
          onClick={handleSubmitAnswer}
          disabled={!isActive || (!answerText.trim() && audioChunksRef.current.length === 0)}
        >
          {currentQuestion === questions.length - 1 ? 'Submit Answer & Finish' : 'Submit Answer'}
        </button>
      </div>

      <div className="navigation-buttons">
        <button
          className="nav-btn"
          onClick={handlePrevious}
          disabled={currentQuestion === 0 || !isActive}
        >
          ← Previous
        </button>
        <button
          className="nav-btn"
          onClick={handleNext}
          disabled={currentQuestion === questions.length - 1 || !isActive}
        >
          Next →
        </button>
      </div>
    </div>
  );
};

export default InterviewPanel;