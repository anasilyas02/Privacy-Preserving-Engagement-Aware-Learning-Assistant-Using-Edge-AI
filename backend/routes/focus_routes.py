from flask import Blueprint, request, jsonify
import time
import random
import logging

logger = logging.getLogger(__name__)

focus_bp = Blueprint('focus', __name__)

# Store active sessions
active_sessions = {}

@focus_bp.route('/focus/start', methods=['POST', 'OPTIONS'])
def start_session():
    """Start a focus monitoring session"""
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json() or {}
        user_id = data.get('userId', 'anonymous')
        
        # Create new session
        session_id = f"{user_id}_{int(time.time())}_{random.randint(1000, 9999)}"
        active_sessions[session_id] = {
            'user_id': user_id,
            'start_time': time.time(),
            'data': [],
            'focus_scores': [],
            'warnings': []
        }
        
        logger.info(f"✅ Session started: {session_id}")
        
        return jsonify({
            'success': True,
            'sessionId': session_id,
            'message': 'Session started successfully'
        })
    except Exception as e:
        logger.error(f"❌ Error starting session: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@focus_bp.route('/focus/end', methods=['POST', 'OPTIONS'])
def end_session():
    """End a focus monitoring session"""
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json() or {}
        session_id = data.get('sessionId')
        
        if session_id and session_id in active_sessions:
            session_data = active_sessions[session_id]
            session_data['end_time'] = time.time()
            
            # Calculate summary statistics
            focus_scores = session_data.get('focus_scores', [])
            if focus_scores:
                summary = {
                    'average_focus': sum(focus_scores) / len(focus_scores),
                    'peak_focus': max(focus_scores),
                    'lowest_focus': min(focus_scores),
                    'duration': session_data['end_time'] - session_data['start_time'],
                    'total_warnings': len(session_data.get('warnings', []))
                }
            else:
                summary = {
                    'average_focus': 0,
                    'peak_focus': 0,
                    'lowest_focus': 0,
                    'duration': session_data['end_time'] - session_data['start_time'],
                    'total_warnings': 0
                }
            
            # Store session data (you might want to save to database)
            session_data['summary'] = summary
            
            # Remove from active sessions
            del active_sessions[session_id]
            
            logger.info(f"✅ Session ended: {session_id}")
            
            return jsonify({
                'success': True,
                'summary': summary
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Session not found'
            }), 404
            
    except Exception as e:
        logger.error(f"❌ Error ending session: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@focus_bp.route('/focus/process-frame', methods=['POST', 'OPTIONS'])
def process_frame():
    """Process a video frame for focus analysis"""
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json() or {}
        session_id = data.get('sessionId')
        
        # Generate realistic mock data
        focus_score = random.randint(40, 98)
        engagement_levels = ['focused', 'distracted', 'fatigued', 'absent']
        weights = [0.6, 0.2, 0.15, 0.05]  # Probability weights
        engagement = random.choices(engagement_levels, weights=weights)[0]
        
        # Adjust score based on engagement
        if engagement == 'distracted':
            focus_score = max(20, focus_score - 30)
        elif engagement == 'fatigued':
            focus_score = max(10, focus_score - 40)
        elif engagement == 'absent':
            focus_score = 0
        
        metrics = {
            'blink_rate': random.randint(8, 25),
            'head_movement': round(random.uniform(0, 8), 2),
            'eye_contact': round(random.uniform(0.3, 1.0), 2),
            'face_detected': random.random() > 0.05,
            'confidence': round(random.uniform(0.7, 1.0), 2)
        }
        
        # Store in session if session_id provided
        if session_id and session_id in active_sessions:
            active_sessions[session_id]['focus_scores'].append(focus_score)
            active_sessions[session_id]['data'].append({
                'timestamp': time.time(),
                'focus_score': focus_score,
                'engagement': engagement,
                'metrics': metrics
            })
            
            # Generate warnings for low focus
            if focus_score < 30:
                warning = {
                    'timestamp': time.time(),
                    'message': 'Low focus detected! Please pay attention.',
                    'type': 'distraction'
                }
                active_sessions[session_id]['warnings'].append(warning)
        
        return jsonify({
            'success': True,
            'focusScore': focus_score,
            'engagement': engagement,
            'metrics': metrics
        })
        
    except Exception as e:
        logger.error(f"❌ Error processing frame: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@focus_bp.route('/focus/stats/<session_id>', methods=['GET', 'OPTIONS'])
def get_session_stats(session_id):
    """Get statistics for a session"""
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        if session_id in active_sessions:
            session_data = active_sessions[session_id]
            focus_scores = session_data.get('focus_scores', [])
            
            stats = {
                'duration': time.time() - session_data['start_time'],
                'dataPoints': len(session_data.get('data', [])),
                'averageFocus': sum(focus_scores) / len(focus_scores) if focus_scores else 0,
                'currentFocus': focus_scores[-1] if focus_scores else 0,
                'totalWarnings': len(session_data.get('warnings', [])),
                'warnings': session_data.get('warnings', [])[-5:]  # Last 5 warnings
            }
            
            return jsonify({
                'success': True,
                'stats': stats
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Session not found'
            }), 404
            
    except Exception as e:
        logger.error(f"❌ Error getting stats: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500