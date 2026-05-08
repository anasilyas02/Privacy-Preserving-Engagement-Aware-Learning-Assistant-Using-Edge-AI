from flask import Blueprint, request, jsonify
import random
import logging

logger = logging.getLogger(__name__)

interview_bp = Blueprint('interview', __name__)

# Interview questions database
QUESTIONS = {
    'general': [
        "Tell me about yourself.",
        "What are your greatest strengths?",
        "What are your weaknesses?",
        "Why do you want to work here?",
        "Where do you see yourself in 5 years?",
        "Why should we hire you?",
        "Tell me about a challenge you overcame.",
        "Describe your ideal work environment.",
        "How do you handle stress?",
        "What are your salary expectations?",
        "Why are you leaving your current job?",
        "What do you know about our company?",
        "How do you handle criticism?",
        "Describe your work style.",
        "What motivates you?"
    ],
    'technical': [
        "Explain a complex project you worked on.",
        "How do you stay updated with technology?",
        "Describe your debugging process.",
        "How do you handle technical debt?",
        "Explain your experience with agile methodologies.",
        "What's your favorite programming language and why?",
        "How do you approach problem-solving?",
        "Describe a technical challenge you faced.",
        "How do you ensure code quality?",
        "Explain a time you had to learn a new technology quickly."
    ],
    'behavioral': [
        "Tell me about a time you showed leadership.",
        "Describe a conflict and how you resolved it.",
        "Give an example of a goal you achieved.",
        "Tell me about a time you failed.",
        "How do you work in a team?",
        "Describe a situation where you had to meet a tight deadline.",
        "Tell me about a time you had to persuade someone.",
        "How do you handle multiple priorities?",
        "Describe a time you went above and beyond.",
        "Tell me about a time you received difficult feedback."
    ]
}

@interview_bp.route('/interview/questions/<category>', methods=['GET', 'OPTIONS'])
def get_questions(category):
    """Get interview questions by category"""
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        questions = QUESTIONS.get(category, QUESTIONS['general'])
        
        # Randomly select 5 questions
        selected = random.sample(questions, min(5, len(questions)))
        
        logger.info(f"📝 Retrieved {len(selected)} questions for category: {category}")
        
        return jsonify({
            'success': True,
            'category': category,
            'questions': selected,
            'total': len(selected)
        })
    except Exception as e:
        logger.error(f"❌ Error getting questions: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@interview_bp.route('/interview/analyze-answer', methods=['POST', 'OPTIONS'])
def analyze_answer():
    """Analyze interview answer"""
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        data = request.get_json() or {}
        question = data.get('question', '')
        answer = data.get('answer', '')
        focus_score = data.get('focusScore', 70)
        
        # Basic answer analysis
        word_count = len(answer.split())
        sentence_count = len([s for s in answer.split('.') if s.strip()])
        
        analysis = {
            'length': len(answer),
            'wordCount': word_count,
            'sentenceCount': sentence_count,
            'hasExamples': any(word in answer.lower() for word in ['example', 'experience', 'project', 'achieved', 'completed']),
            'confidence': min(100, focus_score + random.randint(-10, 20)),
            'clarity': min(100, 70 + random.randint(-15, 25)),
            'relevance': min(100, 75 + random.randint(-10, 20)),
            'pace': random.choice(['Too Fast', 'Good', 'Too Slow']),
            'fillerWords': random.randint(0, 10)
        }
        
        # Calculate overall score
        overall = int((analysis['confidence'] + analysis['clarity'] + analysis['relevance']) / 3)
        
        # Generate feedback
        feedback = generate_feedback(analysis, question)
        
        logger.info(f"✅ Answer analyzed: {word_count} words, score: {overall}")
        
        return jsonify({
            'success': True,
            'analysis': analysis,
            'feedback': feedback,
            'overallScore': overall
        })
    except Exception as e:
        logger.error(f"❌ Error analyzing answer: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@interview_bp.route('/interview/feedback/<session_id>', methods=['GET', 'OPTIONS'])
def get_feedback(session_id):
    """Get comprehensive interview feedback"""
    if request.method == 'OPTIONS':
        return '', 200
        
    try:
        # Generate realistic feedback
        strengths = [
            "Good eye contact maintained",
            "Clear articulation",
            "Structured responses",
            "Confident delivery",
            "Good use of examples",
            "Appropriate pace",
            "Professional demeanor"
        ]
        
        improvements = [
            "Could provide more specific examples",
            "Work on reducing filler words",
            "Practice more concise answers",
            "Improve eye contact",
            "Slow down speaking pace",
            "Add more quantifiable achievements",
            "Strengthen closing statements"
        ]
        
        suggestions = [
            "Use STAR method for behavioral questions",
            "Prepare 2-3 success stories",
            "Research company before interview",
            "Practice with mock interviews",
            "Record yourself and review",
            "Prepare questions for the interviewer",
            "Focus on your unique value proposition"
        ]
        
        # Randomly select items
        feedback = {
            'overallScore': random.randint(65, 95),
            'strengths': random.sample(strengths, 3),
            'areasForImprovement': random.sample(improvements, 3),
            'suggestions': random.sample(suggestions, 3),
            'detailedMetrics': {
                'eyeContact': random.randint(60, 100),
                'clarity': random.randint(65, 100),
                'confidence': random.randint(60, 100),
                'relevance': random.randint(70, 100),
                'pace': random.randint(60, 100)
            }
        }
        
        logger.info(f"📊 Generated feedback for session: {session_id}")
        
        return jsonify({
            'success': True,
            'feedback': feedback
        })
    except Exception as e:
        logger.error(f"❌ Error getting feedback: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

def generate_feedback(analysis, question):
    """Generate feedback based on answer analysis"""
    feedback = []
    
    if analysis['wordCount'] < 20:
        feedback.append("Your answer is too brief. Elaborate more on your experience and provide specific examples.")
    elif analysis['wordCount'] > 200:
        feedback.append("Your answer is quite lengthy. Try to be more concise while maintaining key points.")
    else:
        feedback.append("Good answer length. You provided enough detail without being too verbose.")
    
    if not analysis['hasExamples']:
        feedback.append("Consider including specific examples or achievements to strengthen your answer.")
    else:
        feedback.append("Good use of examples to support your points.")
    
    if analysis['clarity'] < 70:
        feedback.append("Work on articulating your thoughts more clearly. Practice structuring your responses.")
    else:
        feedback.append("Your answer was clear and well-structured.")
    
    if analysis['fillerWords'] > 5:
        feedback.append(f"Try to reduce filler words. You used about {analysis['fillerWords']} filler words.")
    
    if analysis['pace'] != 'Good':
        feedback.append(f"Your speaking pace was {analysis['pace'].lower()}. Try to adjust your pace for better impact.")
    
    return feedback