import cv2
import numpy as np

class FaceTracker:
    def __init__(self):
        # Load Haar cascade for face detection
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        self.eye_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_eye.xml'
        )
        print("✅ Using OpenCV fallback mode")
        
    def process(self, frame):
        """Process frame using OpenCV only"""
        results = {
            'face_detected': False,
            'face_bbox': None,
            'confidence': 0,
            'eye_open': True,
            'blink_detected': False
        }
        
        if frame is None:
            return results
            
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Detect faces
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        
        if len(faces) > 0:
            x, y, w, h = faces[0]
            results['face_detected'] = True
            results['face_bbox'] = (x, y, w, h)
            results['confidence'] = 0.8
            
            # Detect eyes in the face region
            roi_gray = gray[y:y+h, x:x+w]
            eyes = self.eye_cascade.detectMultiScale(roi_gray)
            results['eye_open'] = len(eyes) >= 2
            
        return results