import numpy as np
from collections import deque

class FocusScoreCalculator:
    def __init__(self):
        self.weight_face_presence = 0.2
        self.weight_eye_contact = 0.3
        self.weight_head_pose = 0.2
        self.weight_blink_rate = 0.1
        self.weight_speech = 0.2
        
        # Historical data for adaptive thresholds
        self.history_length = 300  # 10 seconds at 30fps
        self.face_presence_history = deque(maxlen=self.history_length)
        self.eye_contact_history = deque(maxlen=self.history_length)
        self.head_pose_history = deque(maxlen=self.history_length)
        self.blink_rate_history = deque(maxlen=self.history_length)
        self.speech_history = deque(maxlen=self.history_length)
        
    def calculate(self, visual_features, audio_features, session_data):
        """Calculate overall focus score"""
        scores = {}
        
        # Face presence score
        scores['face_presence'] = self.calculate_face_presence(visual_features)
        self.face_presence_history.append(scores['face_presence'])
        
        # Eye contact score
        scores['eye_contact'] = self.calculate_eye_contact(visual_features)
        self.eye_contact_history.append(scores['eye_contact'])
        
        # Head pose score
        scores['head_pose'] = self.calculate_head_pose_score(visual_features)
        self.head_pose_history.append(scores['head_pose'])
        
        # Blink rate score
        scores['blink_rate'] = self.calculate_blink_rate_score(visual_features)
        self.blink_rate_history.append(scores['blink_rate'])
        
        # Speech score
        scores['speech'] = self.calculate_speech_score(audio_features)
        self.speech_history.append(scores['speech'])
        
        # Calculate weighted average
        total_score = (
            scores['face_presence'] * self.weight_face_presence +
            scores['eye_contact'] * self.weight_eye_contact +
            scores['head_pose'] * self.weight_head_pose +
            scores['blink_rate'] * self.weight_blink_rate +
            scores['speech'] * self.weight_speech
        )
        
        # Normalize to 0-100
        total_score = min(100, max(0, total_score * 100))
        
        return total_score
    
    def calculate_face_presence(self, features):
        """Calculate face presence score"""
        if not features.get('face_detected', False):
            return 0
            
        # Higher score for consistent face detection
        confidence = features.get('confidence', 0.5)
        
        # Consider historical presence
        if len(self.face_presence_history) > 0:
            avg_presence = np.mean(list(self.face_presence_history)[-30:])  # Last second
            confidence = (confidence + avg_presence) / 2
            
        return confidence
    
    def calculate_eye_contact(self, features):
        """Calculate eye contact score"""
        gaze = features.get('gaze_direction', (0, 0))
        
        # Score based on gaze deviation from center
        gaze_x, gaze_y = gaze
        deviation = np.sqrt(gaze_x**2 + gaze_y**2)
        
        # Convert to score (0-1)
        score = max(0, 1 - deviation)
        
        # Consider eye openness
        if not features.get('eye_open', True):
            score *= 0.5
            
        return score
    
    def calculate_head_pose_score(self, features):
        """Calculate head pose score"""
        pose = features.get('head_pose', (0, 0, 0))
        
        # Ideal pose is looking straight (0,0,0)
        yaw, pitch, roll = pose
        
        # Calculate deviation from ideal
        deviation = np.sqrt(yaw**2 + pitch**2 + roll**2) / 180  # Normalize
        
        # Convert to score
        score = max(0, 1 - deviation)
        
        return score
    
    def calculate_blink_rate_score(self, features):
        """Calculate blink rate score"""
        blink_rate = features.get('blink_rate', 15)  # Default 15 blinks/min
        
        # Optimal blink rate is 12-15 blinks per minute
        if blink_rate < 5:
            # Too low - possible staring/fixation
            score = 0.3
        elif blink_rate > 30:
            # Too high - possible fatigue/stress
            score = 0.5
        else:
            # Normal range
            score = 1.0 - abs(blink_rate - 15) / 30
            
        return max(0, min(1, score))
    
    def calculate_speech_score(self, audio_features):
        """Calculate speech score"""
        if audio_features is None:
            return 0.5  # Neutral score if no audio
            
        is_speaking = audio_features.get('is_speaking', False)
        pause_duration = audio_features.get('pause_duration', 0)
        
        if is_speaking:
            # Speaking - good for interview
            score = 0.8
        else:
            # Not speaking - check pause duration
            if pause_duration > 3:
                # Long pause - low engagement
                score = max(0, 0.5 - pause_duration / 20)
            else:
                # Short pause - normal
                score = 0.6
                
        return max(0, min(1, score))