import cv2
import numpy as np
import math

class EyeTracker:
    def __init__(self):
        self.blink_counter = 0
        self.ear_threshold = 0.2
        self.consecutive_frames = 0
        self.blink_frames = 3
        self.last_blink_time = None
        self.blink_rate = 0
        self.blink_timestamps = []
        
    def process(self, frame, face_results):
        """Process eye tracking and blink detection"""
        results = {
            'gaze_direction': (0, 0),
            'eye_open': True,
            'blink_detected': False,
            'blink_rate': self.blink_rate
        }
        
        if not face_results.get('face_detected', False):
            return results
            
        landmarks = face_results.get('landmarks', {})
        
        # Calculate Eye Aspect Ratio (EAR)
        left_ear = self.calculate_ear(landmarks.get('left_eye', []))
        right_ear = self.calculate_ear(landmarks.get('right_eye', []))
        
        avg_ear = (left_ear + right_ear) / 2
        
        # Blink detection
        if avg_ear < self.ear_threshold:
            self.consecutive_frames += 1
        else:
            if self.consecutive_frames >= self.blink_frames:
                results['blink_detected'] = True
                self.blink_counter += 1
                self.blink_timestamps.append(cv2.getTickCount() / cv2.getTickFrequency())
                
                # Calculate blink rate (blinks per minute)
                if len(self.blink_timestamps) > 1:
                    time_window = self.blink_timestamps[-1] - self.blink_timestamps[0]
                    if time_window > 0:
                        self.blink_rate = (len(self.blink_timestamps) / time_window) * 60
                
                # Keep only last 2 minutes of timestamps
                current_time = cv2.getTickCount() / cv2.getTickFrequency()
                self.blink_timestamps = [t for t in self.blink_timestamps if current_time - t < 120]
                
            self.consecutive_frames = 0
            
        results['eye_open'] = avg_ear > self.ear_threshold
        results['ear'] = avg_ear
        
        # Gaze estimation (simplified)
        gaze = self.estimate_gaze(landmarks)
        results['gaze_direction'] = gaze
        
        return results
    
    def calculate_ear(self, eye_landmarks):
        """Calculate Eye Aspect Ratio"""
        if len(eye_landmarks) < 6:
            return 0
            
        # Vertical eye landmarks
        v1 = self.euclidean_distance(eye_landmarks[1], eye_landmarks[5])
        v2 = self.euclidean_distance(eye_landmarks[2], eye_landmarks[4])
        
        # Horizontal eye landmarks
        h = self.euclidean_distance(eye_landmarks[0], eye_landmarks[3])
        
        # EAR formula
        ear = (v1 + v2) / (2.0 * h) if h > 0 else 0
        
        return ear
    
    def euclidean_distance(self, point1, point2):
        """Calculate Euclidean distance between two points"""
        return math.sqrt((point1[0] - point2[0])**2 + (point1[1] - point2[1])**2)
    
    def estimate_gaze(self, landmarks):
        """Estimate gaze direction"""
        if not landmarks:
            return (0, 0)
            
        # Simplified gaze estimation based on eye position relative to face center
        left_eye = landmarks.get('left_eye', [])
        right_eye = landmarks.get('right_eye', [])
        
        if not left_eye or not right_eye:
            return (0, 0)
            
        # Calculate eye centers
        left_center = np.mean(left_eye, axis=0)
        right_center = np.mean(right_eye, axis=0)
        
        # Get nose tip for reference
        nose_tip = landmarks.get('nose_tip', (0, 0))
        
        # Calculate gaze vector
        gaze_x = (left_center[0] + right_center[0]) / 2 - nose_tip[0]
        gaze_y = (left_center[1] + right_center[1]) / 2 - nose_tip[1]
        
        # Normalize
        magnitude = math.sqrt(gaze_x**2 + gaze_y**2)
        if magnitude > 0:
            gaze_x /= magnitude
            gaze_y /= magnitude
            
        return (gaze_x, gaze_y)