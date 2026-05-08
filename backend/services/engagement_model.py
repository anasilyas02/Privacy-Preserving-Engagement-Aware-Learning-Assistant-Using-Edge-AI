import numpy as np
from collections import deque

class EngagementClassifier:
    def __init__(self):
        self.levels = ['focused', 'distracted', 'fatigued', 'absent']
        
        # Thresholds
        self.focus_threshold = 60
        self.distraction_threshold = 40
        self.fatigue_threshold = 30
        
        # Temporal smoothing
        self.state_history = deque(maxlen=30)  # 1 second at 30fps
        self.confidence_history = deque(maxlen=30)
        
    def classify(self, focus_score, visual_features, audio_features):
        """Classify engagement level"""
        results = {
            'level': 'unknown',
            'confidence': 0,
            'probabilities': {}
        }
        
        # Check if user is present
        if not visual_features.get('face_detected', False):
            results['level'] = 'absent'
            results['confidence'] = 0.9
            self.state_history.append('absent')
            self.confidence_history.append(0.9)
            return results
            
        # Calculate probabilities for each level
        probs = self.calculate_probabilities(focus_score, visual_features, audio_features)
        results['probabilities'] = probs
        
        # Get highest probability level
        max_level = max(probs, key=probs.get)
        max_prob = probs[max_level]
        
        # Apply temporal smoothing
        self.state_history.append(max_level)
        self.confidence_history.append(max_prob)
        
        # Get smoothed state
        if len(self.state_history) > 5:
            # Use mode of last few states
            from scipy import stats
            recent_states = list(self.state_history)[-10:]
            try:
                smoothed_level = stats.mode(recent_states)[0][0]
            except:
                smoothed_level = max_level
                
            # Adjust confidence based on consistency
            consistency = recent_states.count(smoothed_level) / len(recent_states)
            smoothed_confidence = max_prob * consistency
            
            results['level'] = smoothed_level
            results['confidence'] = smoothed_confidence
        else:
            results['level'] = max_level
            results['confidence'] = max_prob
            
        return results
    
    def calculate_probabilities(self, focus_score, visual_features, audio_features):
        """Calculate probability for each engagement level"""
        probs = {
            'focused': 0,
            'distracted': 0,
            'fatigued': 0,
            'absent': 0
        }
        
        # Focus score based probability
        if focus_score >= self.focus_threshold:
            probs['focused'] = (focus_score - self.focus_threshold) / 40
            probs['distracted'] = 1 - probs['focused']
        elif focus_score >= self.distraction_threshold:
            probs['distracted'] = (focus_score - self.distraction_threshold) / 20
            probs['fatigued'] = 1 - probs['distracted']
        else:
            probs['fatigued'] = focus_score / self.distraction_threshold
            probs['distracted'] = 1 - probs['fatigued']
            
        # Adjust based on visual features
        if visual_features.get('face_detected', False):
            probs['absent'] = 0
            
            # Blink rate indicates fatigue
            blink_rate = visual_features.get('blink_rate', 15)
            if blink_rate > 25:
                probs['fatigued'] += 0.2
                
            # Head movement indicates distraction
            head_movement = visual_features.get('head_movement', 0)
            if head_movement > 5:
                probs['distracted'] += 0.1
        else:
            probs['absent'] = 1
            
        # Adjust based on audio features
        if audio_features:
            if not audio_features.get('is_speaking', False):
                pause = audio_features.get('pause_duration', 0)
                if pause > 5:
                    probs['distracted'] += 0.15
                elif pause > 10:
                    probs['fatigued'] += 0.2
                    
        # Normalize probabilities
        total = sum(probs.values())
        if total > 0:
            for level in probs:
                probs[level] /= total
                
        return probs