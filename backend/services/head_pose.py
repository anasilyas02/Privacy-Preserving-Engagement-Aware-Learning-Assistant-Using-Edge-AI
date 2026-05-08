import cv2
import numpy as np
import math

class HeadPoseEstimator:
    def __init__(self):
        # 3D model points for head pose estimation
        self.model_points = np.array([
            (0.0, 0.0, 0.0),           # Nose tip
            (0.0, -330.0, -65.0),       # Chin
            (-225.0, 170.0, -135.0),    # Left eye left corner
            (225.0, 170.0, -135.0),     # Right eye right corner
            (-150.0, -150.0, -125.0),    # Left mouth corner
            (150.0, -150.0, -125.0)      # Right mouth corner
        ])
        
        # Camera matrix (will be updated with frame dimensions)
        self.camera_matrix = None
        self.dist_coeffs = np.zeros((4, 1))
        
        # Smoothing
        self.pose_history = []
        self.history_length = 5
        
    def process(self, frame, face_results):
        """Estimate head pose (yaw, pitch, roll)"""
        results = {
            'head_pose': (0, 0, 0),
            'head_movement': 0
        }
        
        if not face_results.get('face_detected', False):
            return results
            
        landmarks = face_results.get('landmarks', {})
        if not landmarks:
            return results
            
        # Get image points from landmarks
        image_points = self.get_image_points(landmarks)
        
        if image_points is None:
            return results
            
        # Update camera matrix based on frame dimensions
        h, w = frame.shape[:2]
        self.camera_matrix = np.array([
            [w, 0, w//2],
            [0, w, h//2],
            [0, 0, 1]
        ], dtype=np.float32)
        
        # Solve PnP
        success, rotation_vector, translation_vector = cv2.solvePnP(
            self.model_points, 
            image_points, 
            self.camera_matrix, 
            self.dist_coeffs
        )
        
        if success:
            # Convert rotation vector to Euler angles
            rotation_matrix, _ = cv2.Rodrigues(rotation_vector)
            pose = self.rotation_matrix_to_euler(rotation_matrix)
            
            # Smooth pose
            self.pose_history.append(pose)
            if len(self.pose_history) > self.history_length:
                self.pose_history.pop(0)
                
            smoothed_pose = np.mean(self.pose_history, axis=0)
            
            # Calculate head movement (change in pose)
            if len(self.pose_history) > 1:
                prev_pose = self.pose_history[-2]
                movement = np.linalg.norm(np.array(smoothed_pose) - np.array(prev_pose))
                results['head_movement'] = movement
            
            results['head_pose'] = tuple(smoothed_pose)
            
        return results
    
    def get_image_points(self, landmarks):
        """Extract 2D image points from facial landmarks"""
        try:
            # Get required points from landmarks
            nose_tip = landmarks.get('nose_tip', (0, 0))
            chin = landmarks.get('chin', (0, 0))
            
            # Eye corners (approximate from eye landmarks)
            left_eye = landmarks.get('left_eye', [])
            right_eye = landmarks.get('right_eye', [])
            
            if left_eye and right_eye:
                left_eye_left = min(left_eye, key=lambda p: p[0])
                right_eye_right = max(right_eye, key=lambda p: p[0])
                
                # Mouth corners (approximate)
                # In a real implementation, you'd get these from face mesh
                # Using nose tip offset as placeholder
                mouth_left = (nose_tip[0] - 50, nose_tip[1] + 50)
                mouth_right = (nose_tip[0] + 50, nose_tip[1] + 50)
                
                # Stack points
                image_points = np.array([
                    nose_tip,
                    chin,
                    left_eye_left,
                    right_eye_right,
                    mouth_left,
                    mouth_right
                ], dtype=np.float32)
                
                return image_points
            else:
                return None
                
        except Exception as e:
            print(f"Error getting image points: {e}")
            return None
    
    def rotation_matrix_to_euler(self, R):
        """Convert rotation matrix to Euler angles"""
        sy = math.sqrt(R[0,0] * R[0,0] + R[1,0] * R[1,0])
        
        singular = sy < 1e-6
        
        if not singular:
            x = math.atan2(R[2,1], R[2,2])
            y = math.atan2(-R[2,0], sy)
            z = math.atan2(R[1,0], R[0,0])
        else:
            x = math.atan2(-R[1,2], R[1,1])
            y = math.atan2(-R[2,0], sy)
            z = 0
            
        return np.degrees([x, y, z])