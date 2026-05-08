from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import cv2
import numpy as np
import base64
import json
import os
import uuid
from datetime import datetime
import sys
import csv
import pickle
from io import StringIO, BytesIO

# Create Flask app
app = Flask(__name__)

# Configure CORS
CORS(app, origins=['http://localhost:5173', 'http://localhost:5174', 'http://localhost:5175'])

# Configuration
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['SESSION_FOLDER'] = 'sessions'
app.config['REPORT_FOLDER'] = 'reports'

# Create necessary directories
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['SESSION_FOLDER'], exist_ok=True)
os.makedirs(app.config['REPORT_FOLDER'], exist_ok=True)

# Store active sessions in memory
active_sessions = {}

# File to save sessions persistently
SESSIONS_FILE = os.path.join(app.config['SESSION_FOLDER'], 'sessions.pkl')

# Try to import mediapipe
try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True 
    mp_face_detection = mp.solutions.face_detection
    mp_face_mesh = mp.solutions.face_mesh
    face_detection = mp_face_detection.FaceDetection(
        model_selection=1,
        min_detection_confidence=0.5
    )
    face_mesh = mp_face_mesh.FaceMesh(
        static_image_mode=False,
        max_num_faces=1,
        refine_landmarks=True,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5
    )
    print("✓ MediaPipe loaded successfully")
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye.xml')
    print("⚠️ MediaPipe not available, using fallback")

class InterviewSession:
    def __init__(self, session_id):
        self.session_id = session_id
        self.start_time = datetime.now()
        self.answers = []
        self.focus_data = []
        self.low_focus_alerts = []
        self.questions = [
            "Tell me about yourself and your professional background.",
            "What interests you about this position?",
            "Describe a challenging project you worked on.",
            "How do you handle tight deadlines?",
            "What are your greatest strengths?",
            "Where do you see yourself in 5 years?",
            "How do you stay updated with industry trends?",
            "Describe a time you worked with a difficult team member.",
            "What's your approach to problem-solving?",
            "Do you have any questions for us?"
        ]
        
    def add_answer(self, question_index, answer_text, audio_file=None):
        self.answers.append({
            'question_index': question_index,
            'question': self.questions[question_index] if question_index < len(self.questions) else "Unknown",
            'answer': answer_text,
            'audio_file': audio_file,
            'timestamp': datetime.now().isoformat()
        })
        
    def add_focus_data(self, focus_score, metrics):
        self.focus_data.append({
            'timestamp': datetime.now().isoformat(),
            'focus_score': focus_score,
            'metrics': metrics
        })
        
        # Check for low focus and create alert
        if focus_score < 50:
            self.low_focus_alerts.append({
                'timestamp': datetime.now().isoformat(),
                'focus_score': focus_score,
                'message': f'⚠️ Low focus detected! Focus score: {focus_score}%',
                'type': 'warning'
            })
        
    def get_average_focus_score(self):
        if not self.focus_data:
            return 0
        return sum(d['focus_score'] for d in self.focus_data) / len(self.focus_data)
    
    def get_low_focus_alerts(self):
        return self.low_focus_alerts
    
    def get_focus_trend(self):
        if len(self.focus_data) < 2:
            return "stable"
        first_half = self.focus_data[:len(self.focus_data)//2]
        second_half = self.focus_data[len(self.focus_data)//2:]
        first_avg = sum(d['focus_score'] for d in first_half) / len(first_half)
        second_avg = sum(d['focus_score'] for d in second_half) / len(second_half)
        if second_avg > first_avg + 5:
            return "improving"
        elif second_avg < first_avg - 5:
            return "declining"
        return "stable"
    
    def get_engagement_distribution(self):
        """Calculate engagement distribution from focus data"""
        if not self.focus_data:
            return {'focused': 0, 'neutral': 0, 'distracted': 0}
        
        focused = sum(1 for d in self.focus_data if d['focus_score'] >= 70)
        neutral = sum(1 for d in self.focus_data if 30 <= d['focus_score'] < 70)
        distracted = sum(1 for d in self.focus_data if d['focus_score'] < 30)
        total = len(self.focus_data)
        
        return {
            'focused': round((focused / total) * 100, 1) if total > 0 else 0,
            'neutral': round((neutral / total) * 100, 1) if total > 0 else 0,
            'distracted': round((distracted / total) * 100, 1) if total > 0 else 0,
            'counts': {'focused': focused, 'neutral': neutral, 'distracted': distracted}
        }

# Load saved sessions from disk
def load_sessions():
    global active_sessions
    if os.path.exists(SESSIONS_FILE):
        try:
            with open(SESSIONS_FILE, 'rb') as f:
                loaded = pickle.load(f)
                if isinstance(loaded, dict):
                    active_sessions = loaded
                    print(f"✓ Loaded {len(active_sessions)} sessions from disk")
                else:
                    print("⚠️ Sessions file corrupted, starting fresh")
                    active_sessions = {}
        except Exception as e:
            print(f"⚠️ Could not load sessions: {e}")
            print("Starting with empty sessions")
            active_sessions = {}
    else:
        print("✓ No existing sessions found, starting fresh")
        active_sessions = {}

# Save sessions to disk
def save_sessions():
    try:
        with open(SESSIONS_FILE, 'wb') as f:
            pickle.dump(active_sessions, f)
        print(f"✓ Saved {len(active_sessions)} sessions to disk")
    except Exception as e:
        print(f"⚠️ Could not save sessions: {e}")

# Load sessions on startup
load_sessions()

def analyze_face_mediapipe(frame):
    try:
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = face_detection.process(rgb_frame)
        
        if not results.detections:
            return {'face_detected': False, 'focus_score': 0, 'warnings': ['No face detected']}
        
        detection = results.detections[0]
        bbox = detection.location_data.relative_bounding_box
        h, w = frame.shape[:2]
        x, y = int(bbox.xmin * w), int(bbox.ymin * h)
        width, height = int(bbox.width * w), int(bbox.height * h)
        
        center_x, center_y = x + width/2, y + height/2
        x_offset = abs(center_x - w/2) / (w/2)
        y_offset = abs(center_y - h/2) / (h/2)
        position_score = max(0, 100 - (x_offset + y_offset) * 50)
        
        face_ratio = (width * height) / (w * h)
        if 0.08 < face_ratio < 0.22:
            size_score = 100
        elif 0.05 < face_ratio < 0.30:
            size_score = 80
        else:
            size_score = 50
        
        confidence_score = int(detection.score[0] * 100)
        
        mesh_results = face_mesh.process(rgb_frame)
        eyes_detected = False
        if mesh_results.multi_face_landmarks:
            eyes_detected = True
        
        eye_score = 80 if eyes_detected else 30
        
        focus_score = int((position_score * 0.35) + (size_score * 0.25) + 
                         (confidence_score * 0.20) + (eye_score * 0.20))
        focus_score = max(0, min(100, focus_score))
        
        warnings = []
        if not eyes_detected:
            warnings.append("Please look at the camera")
        if position_score < 50:
            warnings.append("Center your face in the frame")
        if size_score < 60:
            warnings.append("Adjust your distance from camera")
        
        if focus_score < 30:
            warnings.append(f"🔴 CRITICAL: Very low focus! ({focus_score}%)")
        elif focus_score < 50:
            warnings.append(f"⚠️ Low focus detected! ({focus_score}%)")
        elif focus_score < 70:
            warnings.append(f"📊 Focus could be better ({focus_score}%)")
        
        return {
            'face_detected': True,
            'focus_score': focus_score,
            'warnings': warnings[:3],
            'message': f'Focus: {focus_score}%',
            'metrics': {
                'position_score': position_score,
                'size_score': size_score,
                'confidence_score': confidence_score,
                'eye_score': eye_score,
                'eyes_detected': eyes_detected
            }
        }
        
    except Exception as e:
        print(f"MediaPipe error: {e}")
        return {'face_detected': False, 'focus_score': 0, 'warnings': ['Analysis error']}

def analyze_face_fallback(frame):
    try:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray, 1.1, 4, minSize=(80, 80))
        
        if len(faces) == 0:
            return {'face_detected': False, 'focus_score': 0, 'warnings': ['No face detected']}
        
        x, y, w, h = faces[0]
        h_frame, w_frame = frame.shape[:2]
        
        center_x, center_y = x + w/2, y + h/2
        x_offset = abs(center_x - w_frame/2) / (w_frame/2)
        y_offset = abs(center_y - h_frame/2) / (h_frame/2)
        position_score = max(0, 100 - (x_offset + y_offset) * 50)
        
        face_ratio = (w * h) / (w_frame * h_frame)
        if 0.08 < face_ratio < 0.25:
            size_score = 100
        elif 0.05 < face_ratio < 0.35:
            size_score = 80
        else:
            size_score = 50
        
        roi_gray = gray[y:y+h, x:x+w]
        eyes = eye_cascade.detectMultiScale(roi_gray, 1.1, 5)
        eye_score = 80 if len(eyes) >= 2 else 50 if len(eyes) == 1 else 30
        
        focus_score = int((position_score * 0.4) + (size_score * 0.3) + (eye_score * 0.3))
        
        warnings = []
        if len(eyes) < 2:
            warnings.append("Please look at the camera")
        if position_score < 50:
            warnings.append("Center your face in the frame")
        if size_score < 60:
            warnings.append("Adjust your distance from camera")
        
        if focus_score < 30:
            warnings.append(f"🔴 Critical: Very low focus! ({focus_score}%)")
        elif focus_score < 50:
            warnings.append(f"⚠️ Low focus detected! ({focus_score}%)")
        
        return {
            'face_detected': True,
            'focus_score': focus_score,
            'warnings': warnings,
            'message': f'Focus: {focus_score}%',
            'metrics': {
                'position_score': position_score,
                'size_score': size_score,
                'eye_score': eye_score,
                'eyes_detected': len(eyes) >= 2
            }
        }
        
    except Exception as e:
        print(f"Fallback error: {e}")
        return {'face_detected': False, 'focus_score': 0, 'warnings': ['Analysis error']}

analyze_face = analyze_face_mediapipe if MEDIAPIPE_AVAILABLE else analyze_face_fallback

@app.route('/', methods=['GET'])
def home():
    return jsonify({
        'status': 'Academic AI Learning Assistant Backend',
        'face_detection': 'MediaPipe' if MEDIAPIPE_AVAILABLE else 'Haar Cascade',
        'active_sessions': len(active_sessions)
    })

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'active_sessions': len(active_sessions)
    })

@app.route('/api/start-session', methods=['POST'])
def start_session():
    session_id = str(uuid.uuid4())
    session = InterviewSession(session_id)
    active_sessions[session_id] = session
    save_sessions()
    return jsonify({
        'session_id': session_id,
        'questions': session.questions,
        'message': 'Session started'
    })

@app.route('/api/analyze-frame', methods=['POST'])
def analyze_frame():
    try:
        data = request.json
        session_id = data.get('session_id')
        image_data = data.get('image')
        
        if not image_data:
            return jsonify({'error': 'Missing image'}), 400
        
        if ',' in image_data:
            image_data = image_data.split(',')[1]
        img_bytes = base64.b64decode(image_data)
        nparr = np.frombuffer(img_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return jsonify({'error': 'Invalid image'}), 400
        
        analysis = analyze_face(frame)
        
        # Check for low focus and generate alert
        low_focus_alert = None
        if analysis['face_detected'] and analysis['focus_score'] < 50:
            low_focus_alert = {
                'type': 'warning',
                'message': f'⚠️ Low focus detected! Score: {analysis["focus_score"]}%',
                'score': analysis['focus_score']
            }
        
        if session_id and session_id in active_sessions and analysis['face_detected']:
            active_sessions[session_id].add_focus_data(
                analysis['focus_score'],
                analysis.get('metrics', {})
            )
            save_sessions()
        
        return jsonify({
            'face_detected': analysis['face_detected'],
            'focus_score': analysis['focus_score'],
            'warnings': analysis.get('warnings', []),
            'low_focus_alert': low_focus_alert,
            'metrics': analysis.get('metrics', {}),
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        print(f"Frame analysis error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/save-answer', methods=['POST'])
def save_answer():
    try:
        session_id = request.form.get('session_id')
        question_index = int(request.form.get('question_index'))
        answer_text = request.form.get('answer_text', '')
        
        audio_file = None
        if 'audio' in request.files:
            file = request.files['audio']
            if file and file.filename:
                filename = f"{session_id}_q{question_index}.wav"
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                file.save(filepath)
                audio_file = filepath
        
        if session_id in active_sessions:
            active_sessions[session_id].add_answer(question_index, answer_text, audio_file)
            save_sessions()
            return jsonify({'message': 'Answer saved', 'question_completed': question_index + 1})
        
        return jsonify({'error': 'Session not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/save-analytics', methods=['POST'])
def save_analytics():
    try:
        data = request.json
        session_id = data.get('session_id')
        
        if session_id in active_sessions:
            # Update session with analytics data
            session = active_sessions[session_id]
            session.analytics = {
                'focus_history': data.get('focus_history', []),
                'engagement_distribution': data.get('engagement_distribution', {}),
                'attention_metrics': data.get('attention_metrics', {}),
                'focus_trend': data.get('focus_trend', [])
            }
            save_sessions()
            return jsonify({'message': 'Analytics saved'})
        
        return jsonify({'error': 'Session not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/session-report/<session_id>', methods=['GET'])
def get_session_report(session_id):
    if session_id not in active_sessions:
        return jsonify({'error': 'Session not found'}), 404
    
    session = active_sessions[session_id]
    duration_minutes = (datetime.now() - session.start_time).total_seconds() / 60
    
    return jsonify({
        'session_id': session.session_id,
        'start_time': session.start_time.isoformat(),
        'end_time': datetime.now().isoformat(),
        'duration_seconds': (datetime.now() - session.start_time).total_seconds(),
        'duration_minutes': round(duration_minutes, 1),
        'total_questions': len(session.questions),
        'questions_answered': len(session.answers),
        'questions': session.questions,
        'average_focus_score': session.get_average_focus_score(),
        'focus_trend': session.get_focus_trend(),
        'answers': session.answers,
        'focus_data': session.focus_data,
        'low_focus_alerts': session.get_low_focus_alerts(),
        'engagement_distribution': session.get_engagement_distribution()
    })

@app.route('/api/sessions', methods=['GET'])
def list_sessions():
    sessions_data = []
    for session_id, session in active_sessions.items():
        sessions_data.append({
            'session_id': session.session_id,
            'start_time': session.start_time.isoformat(),
            'questions_completed': len(session.answers),
            'average_focus': session.get_average_focus_score(),
            'low_focus_count': len(session.get_low_focus_alerts())
        })
    return jsonify({'sessions': sessions_data})

@app.route('/api/export-report/<session_id>/<format>', methods=['GET'])
def export_report(session_id, format):
    if session_id not in active_sessions:
        return jsonify({'error': 'Session not found'}), 404
    
    session = active_sessions[session_id]
    duration_minutes = (datetime.now() - session.start_time).total_seconds() / 60
    avg_focus = session.get_average_focus_score()
    engagement_dist = session.get_engagement_distribution()
    
    # CSV Export
    if format == 'csv':
        filename = os.path.join(app.config['REPORT_FOLDER'], f'report_{session_id}.csv')
        
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            
            # Write header
            writer.writerow(['=' * 50])
            writer.writerow(['ACADEMIC AI LEARNING ASSISTANT REPORT'])
            writer.writerow(['=' * 50])
            writer.writerow([])
            
            # Session Information
            writer.writerow(['SESSION INFORMATION'])
            writer.writerow(['Session ID:', session.session_id])
            writer.writerow(['Start Time:', session.start_time.strftime('%Y-%m-%d %H:%M:%S')])
            writer.writerow(['End Time:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
            writer.writerow(['Duration (minutes):', round(duration_minutes, 1)])
            writer.writerow(['Questions Answered:', f"{len(session.answers)}/{len(session.questions)}"])
            writer.writerow([])
            
            # Performance Metrics
            writer.writerow(['PERFORMANCE METRICS'])
            writer.writerow(['Average Focus Score:', f"{avg_focus:.1f}%"])
            writer.writerow(['Focus Trend:', session.get_focus_trend().upper()])
            writer.writerow(['Low Focus Alerts:', len(session.get_low_focus_alerts())])
            writer.writerow([])
            
            # Engagement Distribution
            writer.writerow(['ENGAGEMENT DISTRIBUTION'])
            writer.writerow(['Focused:', f"{engagement_dist['focused']}%"])
            writer.writerow(['Neutral:', f"{engagement_dist['neutral']}%"])
            writer.writerow(['Distracted:', f"{engagement_dist['distracted']}%"])
            writer.writerow([])
            
            # Low Focus Alerts
            alerts = session.get_low_focus_alerts()
            if alerts:
                writer.writerow(['LOW FOCUS ALERTS'])
                writer.writerow(['Timestamp', 'Focus Score', 'Message'])
                for alert in alerts:
                    writer.writerow([alert['timestamp'], alert['focus_score'], alert['message']])
                writer.writerow([])
            
            # Questions and Answers
            writer.writerow(['QUESTIONS AND ANSWERS'])
            writer.writerow(['Q#', 'Question', 'Answer', 'Timestamp'])
            for idx, ans in enumerate(session.answers, 1):
                writer.writerow([idx, ans['question'], ans['answer'] or 'Voice response', ans['timestamp']])
            writer.writerow([])
            
            # Focus Timeline
            writer.writerow(['FOCUS TIMELINE'])
            writer.writerow(['Timestamp', 'Focus Score (%)'])
            for data in session.focus_data:
                writer.writerow([data['timestamp'], data['focus_score']])
            writer.writerow([])
            
            # Summary Statistics
            writer.writerow(['SUMMARY STATISTICS'])
            writer.writerow(['Total Focus Readings:', len(session.focus_data)])
            writer.writerow(['Min Focus Score:', min([d['focus_score'] for d in session.focus_data]) if session.focus_data else 0])
            writer.writerow(['Max Focus Score:', max([d['focus_score'] for d in session.focus_data]) if session.focus_data else 0])
            writer.writerow(['Avg Focus Score:', f"{avg_focus:.1f}%"])
            writer.writerow(['Total Low Focus Events:', len(session.get_low_focus_alerts())])
            writer.writerow([])
            
            # Footer
            writer.writerow(['=' * 50])
            writer.writerow(['Report generated by Academic AI Learning Assistant Platform'])
            writer.writerow(['All data processed locally - Privacy Preserved'])
            writer.writerow(['=' * 50])
        
        return send_file(filename, as_attachment=True, download_name=f'report_{session_id}.csv', mimetype='text/csv')
    
    # JSON Export
    elif format == 'json':
        filename = os.path.join(app.config['REPORT_FOLDER'], f'report_{session_id}.json')
        data = {
            'session_id': session.session_id,
            'start_time': session.start_time.isoformat(),
            'end_time': datetime.now().isoformat(),
            'duration_minutes': round(duration_minutes, 1),
            'questions_answered': len(session.answers),
            'total_questions': len(session.questions),
            'average_focus_score': round(avg_focus, 1),
            'focus_trend': session.get_focus_trend(),
            'engagement_distribution': engagement_dist,
            'answers': session.answers,
            'focus_data': session.focus_data,
            'low_focus_alerts': session.get_low_focus_alerts(),
            'focus_statistics': {
                'total_readings': len(session.focus_data),
                'min_score': min([d['focus_score'] for d in session.focus_data]) if session.focus_data else 0,
                'max_score': max([d['focus_score'] for d in session.focus_data]) if session.focus_data else 0,
                'avg_score': round(avg_focus, 1)
            }
        }
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return send_file(filename, as_attachment=True, download_name=f'report_{session_id}.json', mimetype='application/json')
    
    # TXT Export
    elif format == 'txt':
        filename = os.path.join(app.config['REPORT_FOLDER'], f'report_{session_id}.txt')
        with open(filename, 'w', encoding='utf-8') as f:
            f.write("=" * 70 + "\n")
            f.write("                     ACADEMIC AI LEARNING ASSISTANT REPORT\n")
            f.write("=" * 70 + "\n\n")
            
            f.write("SESSION INFORMATION\n")
            f.write("-" * 70 + "\n")
            f.write(f"Session ID: {session.session_id}\n")
            f.write(f"Start Time: {session.start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"Duration: {duration_minutes:.1f} minutes\n")
            f.write(f"Questions Answered: {len(session.answers)}/{len(session.questions)}\n\n")
            
            f.write("PERFORMANCE METRICS\n")
            f.write("-" * 70 + "\n")
            f.write(f"Average Focus Score: {avg_focus:.1f}%\n")
            f.write(f"Focus Trend: {session.get_focus_trend().upper()}\n")
            f.write(f"Low Focus Alerts: {len(session.get_low_focus_alerts())}\n\n")
            
            f.write("ENGAGEMENT DISTRIBUTION\n")
            f.write("-" * 70 + "\n")
            f.write(f"Focused: {engagement_dist['focused']}%\n")
            f.write(f"Neutral: {engagement_dist['neutral']}%\n")
            f.write(f"Distracted: {engagement_dist['distracted']}%\n\n")
            
            alerts = session.get_low_focus_alerts()
            if alerts:
                f.write("LOW FOCUS ALERTS\n")
                f.write("-" * 70 + "\n")
                for alert in alerts:
                    f.write(f"{alert['timestamp'][11:19]} - {alert['message']}\n")
                f.write("\n")
            
            f.write("QUESTIONS AND ANSWERS\n")
            f.write("-" * 70 + "\n\n")
            for idx, ans in enumerate(session.answers, 1):
                f.write(f"Q{idx}: {ans['question']}\n")
                f.write(f"A: {ans['answer'] or 'Voice response recorded'}\n")
                f.write(f"Time: {ans['timestamp']}\n\n")
            
            if session.focus_data:
                f.write("FOCUS TIMELINE\n")
                f.write("-" * 70 + "\n")
                f.write("Timestamp\t\tFocus Score\n")
                for data in session.focus_data[-20:]:
                    f.write(f"{data['timestamp'][11:19]}\t\t{data['focus_score']}%\n")
            
            f.write("\n" + "=" * 70 + "\n")
            f.write("Report generated by Academic AI Learning Assistant Platform\n")
            f.write("All data processed locally - Privacy Preserved\n")
        return send_file(filename, as_attachment=True, download_name=f'report_{session_id}.txt', mimetype='text/plain')
    
    # HTML Export
    elif format == 'html':
        filename = os.path.join(app.config['REPORT_FOLDER'], f'report_{session_id}.html')
        
        focus_scores = [d['focus_score'] for d in session.focus_data]
        max_focus = max(focus_scores) if focus_scores else 0
        min_focus = min(focus_scores) if focus_scores else 0
        low_focus_count = len(session.get_low_focus_alerts())
        
        # Generate chart data for JavaScript
        focus_timestamps = [d['timestamp'][11:19] for d in session.focus_data[-20:]]
        focus_scores_js = [d['focus_score'] for d in session.focus_data[-20:]]
        
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Interview Report - {session.session_id}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 40px;
            min-height: 100vh;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 20px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        .header h1 {{ font-size: 2.5rem; margin-bottom: 10px; }}
        .print-btn {{
            position: fixed; top: 20px; right: 20px;
            background: #667eea; color: white; border: none;
            padding: 12px 24px; border-radius: 8px; cursor: pointer;
            font-size: 16px; font-weight: bold; z-index: 1000;
            transition: all 0.3s ease;
        }}
        .print-btn:hover {{ background: #5a67d8; transform: translateY(-2px); }}
        .summary-section {{ padding: 40px; background: #f8f9fa; }}
        .stats-grid {{
            display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px; margin-bottom: 30px;
        }}
        .stat-card {{
            background: white; padding: 25px; border-radius: 15px;
            text-align: center; box-shadow: 0 2px 10px rgba(0,0,0,0.05);
            transition: transform 0.3s ease;
        }}
        .stat-card:hover {{ transform: translateY(-5px); }}
        .stat-icon {{ font-size: 2.5rem; margin-bottom: 10px; }}
        .stat-value {{ font-size: 2rem; font-weight: bold; color: #667eea; }}
        .alert-card {{
            background: #fff3e0; border-left: 4px solid #ff9800;
            padding: 15px; margin-bottom: 10px; border-radius: 8px;
        }}
        .alert-critical {{ background: #ffebee; border-left-color: #f44336; }}
        .section {{ padding: 40px; border-bottom: 1px solid #e0e0e0; }}
        .section h2 {{ color: #333; margin-bottom: 25px; }}
        .qa-item {{
            background: #f8f9fa; padding: 20px; border-radius: 12px;
            border-left: 4px solid #667eea; margin-bottom: 20px;
            transition: transform 0.3s ease;
        }}
        .qa-item:hover {{ transform: translateX(5px); }}
        .timeline-item {{
            display: flex; align-items: center; gap: 15px; margin-bottom: 10px;
        }}
        .timeline-bar-container {{
            flex: 1; height: 30px; background: #e0e0e0; border-radius: 15px; overflow: hidden;
        }}
        .timeline-bar {{ height: 100%; border-radius: 15px; display: flex; align-items: center;
                         justify-content: flex-end; padding-right: 10px; color: white; transition: width 0.5s ease; }}
        .footer {{ background: #f8f9fa; padding: 30px; text-align: center; color: #666; }}
        .chart-container {{
            margin: 30px 0;
            padding: 20px;
            background: white;
            border-radius: 15px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.05);
        }}
        canvas {{ max-height: 300px; }}
        @media print {{ .print-btn {{ display: none; }} }}
    </style>
</head>
<body>
    <button class="print-btn" onclick="window.print()">🖨️ Save as PDF</button>
    <div class="container">
        <div class="header">
            <h1>🎯 Academic AI Learning Assistant Report</h1>
            <p>Session ID: {session.session_id}</p>
            <p>Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
        
        <div class="summary-section">
            <div class="stats-grid">
                <div class="stat-card"><div class="stat-icon">⏱️</div>
                    <div class="stat-value">{duration_minutes:.0f} min</div><div>Duration</div></div>
                <div class="stat-card"><div class="stat-icon">📝</div>
                    <div class="stat-value">{len(session.answers)}/{len(session.questions)}</div><div>Questions</div></div>
                <div class="stat-card"><div class="stat-icon">🎯</div>
                    <div class="stat-value">{avg_focus:.0f}%</div><div>Avg Focus</div></div>
                <div class="stat-card"><div class="stat-icon">⚠️</div>
                    <div class="stat-value">{low_focus_count}</div><div>Low Focus Alerts</div></div>
            </div>
            
            <div class="stats-grid">
                <div class="stat-card"><div class="stat-icon">🎯</div>
                    <div class="stat-value">{engagement_dist['focused']}%</div><div>Focused</div></div>
                <div class="stat-card"><div class="stat-icon">😐</div>
                    <div class="stat-value">{engagement_dist['neutral']}%</div><div>Neutral</div></div>
                <div class="stat-card"><div class="stat-icon">😴</div>
                    <div class="stat-value">{engagement_dist['distracted']}%</div><div>Distracted</div></div>
                <div class="stat-card"><div class="stat-icon">📈</div>
                    <div class="stat-value">{session.get_focus_trend().upper()}</div><div>Trend</div></div>
            </div>
            
            <div class="chart-container">
                <h3 style="margin-bottom: 15px;">Focus Score Trend</h3>
                <canvas id="focusChart"></canvas>
            </div>
            
            <div class="chart-container">
                <h3 style="margin-bottom: 15px;">Engagement Distribution</h3>
                <canvas id="engagementChart"></canvas>
            </div>
        </div>
        
        <div class="section">
            <h2>⚠️ Low Focus Alerts</h2>
"""
        
        alerts = session.get_low_focus_alerts()
        if alerts:
            for alert in alerts:
                alert_class = "alert-critical" if alert['focus_score'] < 30 else "alert-card"
                html_content += f"""
            <div class="{alert_class}">
                <strong>{alert['timestamp'][11:19]}</strong> - {alert['message']}
            </div>
"""
        else:
            html_content += '<p>✅ No low focus alerts during this session! Great job!</p>'
        
        html_content += """
        </div>
        
        <div class="section">
            <h2>📋 Questions & Answers</h2>
"""
        for idx, ans in enumerate(session.answers, 1):
            html_content += f"""
            <div class="qa-item">
                <strong>Q{idx}:</strong> {ans['question']}<br>
                <strong>A:</strong> {ans['answer'] or 'Voice response recorded'}<br>
                <small>Time: {ans['timestamp']}</small>
            </div>
"""
        
        html_content += f"""
        </div>
        
        <div class="section">
            <h2>📈 Focus Timeline</h2>
"""
        for data in session.focus_data[-15:]:
            score = data['focus_score']
            color = '#4caf50' if score >= 70 else '#ff9800' if score >= 40 else '#f44336'
            html_content += f"""
            <div class="timeline-item">
                <div style="min-width:80px">{data['timestamp'][11:19]}</div>
                <div class="timeline-bar-container">
                    <div class="timeline-bar" style="width: {score}%; background: {color}">
                        {score if score > 20 else ''}%
                    </div>
                </div>
                <div>{score}%</div>
            </div>
"""
        
        html_content += f"""
        </div>
        
        <div class="footer">
            <p>🤖 Generated by Academic AI Learning Assistant Platform</p>
            <p>🔒 All data processed locally - Your privacy is preserved</p>
        </div>
    </div>
    
    <script>
        // Focus Trend Chart
        const focusCtx = document.getElementById('focusChart').getContext('2d');
        new Chart(focusCtx, {{
            type: 'line',
            data: {{
                labels: {focus_timestamps},
                datasets: [{{
                    label: 'Focus Score (%)',
                    data: {focus_scores_js},
                    borderColor: '#667eea',
                    backgroundColor: 'rgba(102, 126, 234, 0.1)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.4
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: true,
                scales: {{
                    y: {{
                        beginAtZero: true,
                        max: 100,
                        title: {{
                            display: true,
                            text: 'Focus Score (%)'
                        }}
                    }},
                    x: {{
                        title: {{
                            display: true,
                            text: 'Time'
                        }}
                    }}
                }},
                plugins: {{
                    legend: {{
                        position: 'top',
                    }},
                    tooltip: {{
                        callbacks: {{
                            label: function(context) {{
                                return `Focus Score: ${{context.raw}}%`;
                            }}
                        }}
                    }}
                }}
            }}
        }});
        
        // Engagement Distribution Chart
        const engagementCtx = document.getElementById('engagementChart').getContext('2d');
        new Chart(engagementCtx, {{
            type: 'doughnut',
            data: {{
                labels: ['Focused', 'Neutral', 'Distracted'],
                datasets: [{{
                    data: [{engagement_dist['focused']}, {engagement_dist['neutral']}, {engagement_dist['distracted']}],
                    backgroundColor: ['#4caf50', '#ff9800', '#f44336'],
                    borderWidth: 0
                }}]
            }},
            options: {{
                responsive: true,
                maintainAspectRatio: true,
                plugins: {{
                    legend: {{
                        position: 'bottom',
                    }},
                    tooltip: {{
                        callbacks: {{
                            label: function(context) {{
                                return `${{context.label}}: ${{context.raw}}%`;
                            }}
                        }}
                    }}
                }}
            }}
        }});
    </script>
</body>
</html>"""
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return send_file(filename, as_attachment=True, download_name=f'report_{session_id}.html', mimetype='text/html')
    
    else:
        return jsonify({'error': f'Format {format} not supported. Supported formats: json, txt, csv, html'}), 400

if __name__ == '__main__':
    print("\n" + "=" * 60)
    print("🚀 Academic AI Learning Assistant - Backend")
    print("=" * 60)
    print(f"✓ Face Detection: {'MediaPipe' if MEDIAPIPE_AVAILABLE else 'Haar Cascade'}")
    print(f"✓ Sessions Loaded: {len(active_sessions)}")
    print(f"📡 Server: http://localhost:5000")
    print(f"📊 Supported Export Formats: JSON, TXT, CSV, HTML")
    print("=" * 60 + "\n")
    app.run(debug=True, port=5000, host='0.0.0.0')