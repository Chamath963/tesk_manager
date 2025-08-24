from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
import openai
import os
from src.models.user import db, User
from src.models.track import Track
from src.models.task import Task
from src.models.advice import Advice
from src.models.session import Session
from datetime import datetime, timedelta

ai_bp = Blueprint('ai', __name__)

# Initialize OpenAI client
client = openai.OpenAI(
  api_key=os.getenv(\'OPENAI_API_KEY\'),
    base_url=os.getenv('OPENAI_API_BASE')
)

@ai_bp.route('/ai/improve-plan', methods=['POST'])
@jwt_required()
def improve_plan():
    user_id = get_jwt_identity()
    data = request.get_json()
    track_id = data.get('track_id')
    improvement_type = data.get('type', 'general')  # general, speed, quality, compress
    
    # Get track and tasks
    track = Track.query.filter_by(id=track_id, user_id=user_id).first()
    if not track:
        return jsonify({'error': 'Track not found'}), 404
    
    tasks = Task.query.filter_by(track_id=track_id).all()
    
    # Prepare context for AI
    context = f"""
    Track: {track.title}
    Description: {track.description}
    
    Current Tasks:
    """
    
    for task in tasks:
        context += f"- {task.title}: {task.description} (Status: {task.status})\n"
    
    # Create prompt based on improvement type
    if improvement_type == 'speed':
        prompt = f"Analyze this project plan and suggest improvements to increase execution speed:\n\n{context}\n\nProvide specific, actionable recommendations to accelerate progress."
    elif improvement_type == 'quality':
        prompt = f"Analyze this project plan and suggest improvements to increase quality:\n\n{context}\n\nProvide specific recommendations to improve the quality of deliverables."
    elif improvement_type == 'compress':
        prompt = f"Analyze this project plan and compress it for 2x pace over the next 7 days:\n\n{context}\n\nReorganize tasks and suggest a compressed timeline."
    else:
        prompt = f"Analyze this project plan and provide general improvement suggestions:\n\n{context}\n\nProvide actionable recommendations to improve the plan."
    
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are an AI execution coach. Provide practical, actionable advice for project management and task execution."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500
        )
        
        advice_content = response.choices[0].message.content
        
        # Save as advice
        advice = Advice(
            user_id=user_id,
            title=f"AI Plan Improvement - {improvement_type.title()}",
            content=advice_content,
            source='ai'
        )
        
        db.session.add(advice)
        db.session.commit()
        
        return jsonify({
            'advice': advice.to_dict(),
            'suggestions': advice_content
        })
        
    except Exception as e:
        return jsonify({'error': f'AI service error: {str(e)}'}), 500

@ai_bp.route('/ai/suggest-tasks', methods=['POST'])
@jwt_required()
def suggest_tasks():
    user_id = get_jwt_identity()
    data = request.get_json()
    track_id = data.get('track_id')
    context = data.get('context', '')
    
    track = Track.query.filter_by(id=track_id, user_id=user_id).first()
    if not track:
        return jsonify({'error': 'Track not found'}), 404
    
    prompt = f"""
    Project: {track.title}
    Description: {track.description}
    Additional Context: {context}
    
    Suggest 3-5 specific, actionable tasks to move this project forward. For each task, provide:
    1. Task title
    2. Brief description
    3. Definition of done
    4. Why this task is important now
    
    Format as JSON array with objects containing: title, description, definition_of_done, why_now
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are an AI execution coach. Suggest practical, specific tasks that move projects forward. Always respond with valid JSON."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=800
        )
        
        # Parse the response as JSON
        import json
        suggestions = json.loads(response.choices[0].message.content)
        
        return jsonify({'task_suggestions': suggestions})
        
    except Exception as e:
        return jsonify({'error': f'AI service error: {str(e)}'}), 500

@ai_bp.route('/ai/coach-feedback', methods=['POST'])
@jwt_required()
def coach_feedback():
    user_id = get_jwt_identity()
    data = request.get_json()
    timeframe = data.get('timeframe', 'week')  # week, month
    
    # Get user's recent activity
    if timeframe == 'week':
        since_date = datetime.utcnow() - timedelta(days=7)
    else:
        since_date = datetime.utcnow() - timedelta(days=30)
    
    # Get sessions, completed tasks, etc.
    sessions = Session.query.filter_by(user_id=user_id).filter(Session.created_at >= since_date).all()
    completed_tasks = Task.query.join(Track).filter(Track.user_id == user_id, Task.completed_at >= since_date).all()
    
    completed_sessions = [s for s in sessions if s.status == 'completed']
    total_minutes = sum(s.actual_duration_minutes or 0 for s in completed_sessions)
    
    context = f"""
    User Activity Analysis ({timeframe}):
    - Total sessions: {len(completed_sessions)}
    - Total focused minutes: {total_minutes}
    - Tasks completed: {len(completed_tasks)}
    - Average session length: {total_minutes / len(completed_sessions) if completed_sessions else 0:.1f} minutes
    
    Recent completed tasks:
    """
    
    for task in completed_tasks[:5]:  # Last 5 tasks
        context += f"- {task.title}\n"
    
    prompt = f"""
    {context}
    
    As an honest execution coach, provide:
    1. Verdict: Improving / Stable / Slipping
    2. Evidence supporting your verdict
    3. 3-5 targeted recommendations
    4. A 48-hour micro-plan to regain or maintain momentum
    
    Be direct and actionable.
    """
    
    try:
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a direct, honest execution coach. Provide clear assessments and actionable advice."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=600
        )
        
        feedback = response.choices[0].message.content
        
        # Save as advice
        advice = Advice(
            user_id=user_id,
            title=f"Coach Feedback - {timeframe.title()}",
            content=feedback,
            source='ai',
            is_pinned=True
        )
        
        db.session.add(advice)
        db.session.commit()
        
        return jsonify({
            'feedback': feedback,
            'advice': advice.to_dict()
        })
        
    except Exception as e:
        return jsonify({'error': f'AI service error: {str(e)}'}), 500

@ai_bp.route('/ai/natural-command', methods=['POST'])
@jwt_required()
def natural_command():
    user_id = get_jwt_identity()
    data = request.get_json()
    command = data.get('command', '')
    
    # Simple command parsing - in a real app, you'd use more sophisticated NLP
    response_text = "I understand you want to: " + command + ". This feature is being developed."
    
    if "30 minutes" in command.lower():
        # Find a quick task
        tracks = Track.query.filter_by(user_id=user_id, status='active').all()
        if tracks:
            response_text = f"For a 30-minute session, I recommend working on: {tracks[0].title}. Focus on the primary task or break down a larger task into smaller steps."
    
    elif "compress" in command.lower() and "2x" in command.lower():
        response_text = "To compress your pace to 2x speed, I recommend: 1) Focus only on essential tasks, 2) Use shorter 25-minute sessions, 3) Eliminate non-critical activities, 4) Batch similar tasks together."
    
    return jsonify({'response': response_text})

