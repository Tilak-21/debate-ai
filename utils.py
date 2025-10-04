import json
import os
import glob
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import streamlit as st

def load_flashcards(filename: str = "data/flashcards.json") -> List[Dict]:
    """Load flashcards from JSON file"""
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Flashcards file {filename} not found")
        return []
    except json.JSONDecodeError:
        print(f"Error parsing flashcards file {filename}")
        return []

def save_flashcards(flashcards: List[Dict], filename: str = "data/flashcards.json"):
    """Save flashcards to JSON file"""
    try:
        with open(filename, 'w') as f:
            json.dump(flashcards, f, indent=2)
    except Exception as e:
        print(f"Error saving flashcards: {e}")

def get_transcript_files(directory: str = "data/transcripts") -> List[str]:
    """Get list of all transcript files"""
    try:
        pattern = os.path.join(directory, "*.json")
        files = glob.glob(pattern)
        # Sort by modification time, newest first
        files.sort(key=os.path.getmtime, reverse=True)
        return files
    except Exception as e:
        print(f"Error loading transcript files: {e}")
        return []

def load_transcript(filepath: str) -> Optional[Dict]:
    """Load a specific transcript file"""
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading transcript {filepath}: {e}")
        return None

def format_timestamp(timestamp_str: str) -> str:
    """Format ISO timestamp to readable format"""
    try:
        dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return timestamp_str

def calculate_debate_stats(transcripts_dir: str = "data/transcripts") -> Dict:
    """Calculate overall debate statistics from all transcripts"""
    transcript_files = get_transcript_files(transcripts_dir)

    if not transcript_files:
        return {
            "total_debates": 0,
            "total_rounds": 0,
            "average_score": 0,
            "best_score": 0,
            "improvement_trend": 0,
            "topics_practiced": []
        }

    total_debates = len(transcript_files)
    total_rounds = 0
    all_scores = []
    topics = set()
    recent_scores = []

    for filepath in transcript_files:
        transcript = load_transcript(filepath)
        if transcript:
            total_rounds += transcript.get("rounds", 0)

            if "total_score" in transcript:
                all_scores.append(transcript["total_score"])
                # Get recent scores for trend analysis (last 5 debates)
                if len(recent_scores) < 10:
                    recent_scores.append(transcript["total_score"])

            if "topic" in transcript:
                topics.add(transcript["topic"])

    average_score = sum(all_scores) / len(all_scores) if all_scores else 0
    best_score = max(all_scores) if all_scores else 0

    # Calculate improvement trend (simple linear trend of recent scores)
    improvement_trend = 0
    if len(recent_scores) >= 3:
        # Simple trend: compare first half vs second half of recent scores
        mid = len(recent_scores) // 2
        first_half_avg = sum(recent_scores[:mid]) / mid
        second_half_avg = sum(recent_scores[mid:]) / (len(recent_scores) - mid)
        improvement_trend = second_half_avg - first_half_avg

    return {
        "total_debates": total_debates,
        "total_rounds": total_rounds,
        "average_score": round(average_score, 1),
        "best_score": round(best_score, 1),
        "improvement_trend": round(improvement_trend, 1),
        "topics_practiced": list(topics)
    }

def validate_api_keys() -> Dict[str, bool]:
    """Check if API keys are available"""
    return {
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
        "elevenlabs": bool(os.getenv("ELEVENLABS_API_KEY"))
    }

def get_score_color(score: float) -> str:
    """Get color for score display based on value"""
    if score >= 8:
        return "green"
    elif score >= 6:
        return "orange"
    else:
        return "red"

def format_score_display(scores: Dict) -> str:
    """Format scores for display with colors"""
    formatted = []
    categories = ["clarity", "persuasiveness", "structure", "evidence"]

    for category in categories:
        if category in scores:
            score = scores[category]
            color = get_score_color(score)
            formatted.append(f"**{category.title()}**: :{color}[{score}/10]")

    return " | ".join(formatted)

def create_practice_suggestions(stats: Dict, recent_scores: List[Dict]) -> List[str]:
    """Generate practice suggestions based on performance"""
    suggestions = []

    if stats["average_score"] < 6:
        suggestions.append("Focus on fundamental debate structure: opening statement, evidence, rebuttal, conclusion")

    if recent_scores:
        # Analyze weak areas from recent performances
        weak_areas = {}
        for score_dict in recent_scores[-5:]:  # Last 5 debates
            for category, score in score_dict.items():
                if category != "suggestion" and isinstance(score, (int, float)):
                    if category not in weak_areas:
                        weak_areas[category] = []
                    weak_areas[category].append(score)

        # Find consistently weak areas
        for category, scores in weak_areas.items():
            avg_score = sum(scores) / len(scores)
            if avg_score < 6:
                if category == "clarity":
                    suggestions.append("Work on expressing ideas more clearly - practice explaining complex topics simply")
                elif category == "persuasiveness":
                    suggestions.append("Strengthen your persuasive techniques - use more emotional appeals and compelling examples")
                elif category == "structure":
                    suggestions.append("Improve argument organization - practice outlining before speaking")
                elif category == "evidence":
                    suggestions.append("Incorporate more facts and credible sources into your arguments")

    if stats["improvement_trend"] < 0:
        suggestions.append("Your recent scores show room for improvement - try focusing on one skill at a time")

    if len(stats["topics_practiced"]) < 3:
        suggestions.append("Practice with more diverse topics to build adaptability")

    # Default suggestions if none generated
    if not suggestions:
        suggestions = [
            "Great progress! Try debating more complex or controversial topics",
            "Challenge yourself with topics outside your expertise",
            "Practice impromptu debates with random topics"
        ]

    return suggestions[:3]  # Return top 3 suggestions

def export_transcript_summary(transcript_data: Dict, format: str = "text") -> str:
    """Export transcript in various formats"""
    if format == "text":
        output = f"Debate Transcript: {transcript_data.get('topic', 'Unknown Topic')}\n"
        output += f"Date: {datetime.now().strftime('%Y-%m-%d')}\n"
        output += f"Rounds: {transcript_data.get('rounds', 0)}\n"
        output += f"Overall Score: {transcript_data.get('total_score', 0)}/10\n\n"

        if "average_scores" in transcript_data:
            output += "Scores by Category:\n"
            for category, score in transcript_data["average_scores"].items():
                output += f"- {category.title()}: {score}/10\n"
            output += "\n"

        if "conversation_history" in transcript_data:
            output += "Conversation:\n"
            for msg in transcript_data["conversation_history"]:
                role = "You" if msg["role"] == "user" else "AI Opponent"
                output += f"\n{role}: {msg['content']}\n"

                if "feedback" in msg:
                    feedback = msg["feedback"]
                    output += f"Feedback - Clarity: {feedback.get('clarity', 'N/A')}, "
                    output += f"Persuasiveness: {feedback.get('persuasiveness', 'N/A')}, "
                    output += f"Structure: {feedback.get('structure', 'N/A')}, "
                    output += f"Evidence: {feedback.get('evidence', 'N/A')}\n"
                    if feedback.get('suggestion'):
                        output += f"Suggestion: {feedback['suggestion']}\n"

        return output

    elif format == "json":
        return json.dumps(transcript_data, indent=2)

    else:
        return str(transcript_data)

def setup_streamlit_config():
    """Configure Streamlit page settings"""
    st.set_page_config(
        page_title="Debate AI Coach",
        page_icon="◯",
        layout="wide",
        initial_sidebar_state="expanded"
    )

    # Custom CSS for dark Apple-like styling
    st.markdown("""
    <style>
    /* Import Inter font similar to Apple's SF Pro */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    /* Global dark mode styling */
    .stApp {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        background: linear-gradient(135deg, #1a1a1a 0%, #2d2d2d 100%);
        color: #f5f5f7;
    }

    /* Main content area */
    .main .block-container {
        padding-top: 2rem;
        padding-bottom: 2rem;
        max-width: 1200px;
    }

    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background: rgba(30, 30, 30, 0.95);
        backdrop-filter: blur(20px);
        border-right: 1px solid rgba(255, 255, 255, 0.1);
    }

    /* Sidebar collapse button */
    button[kind="header"] {
        color: #f5f5f7 !important;
        background: transparent !important;
    }

    button[kind="header"]:hover {
        background: rgba(255, 255, 255, 0.1) !important;
    }

    /* Headers */
    h1, h2, h3 {
        font-weight: 600;
        color: #f5f5f7;
        letter-spacing: -0.02em;
    }

    h1 {
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
    }

    h2 {
        font-size: 1.75rem;
        margin-bottom: 1rem;
    }

    h3 {
        font-size: 1.25rem;
        margin-bottom: 0.75rem;
    }

    /* Text elements */
    p, span, div {
        color: #e5e5e7;
    }

    /* Cards and containers */
    .stMetric {
        background: rgba(45, 45, 45, 0.8);
        padding: 1.5rem;
        border-radius: 12px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
        backdrop-filter: blur(10px);
    }

    /* Buttons */
    .stButton > button {
        background: #0A84FF;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.75rem 1.5rem;
        font-weight: 500;
        transition: all 0.2s ease;
        box-shadow: 0 2px 8px rgba(10, 132, 255, 0.3);
    }

    .stButton > button:hover {
        background: #0066CC;
        transform: translateY(-1px);
        box-shadow: 0 4px 16px rgba(10, 132, 255, 0.4);
    }

    /* Input fields */
    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea {
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 8px;
        padding: 0.75rem;
        background: rgba(45, 45, 45, 0.8);
        color: #f5f5f7;
        font-family: inherit;
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }

    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: #0A84FF;
        box-shadow: 0 0 0 3px rgba(10, 132, 255, 0.2);
        outline: none;
    }

    /* Selectbox */
    .stSelectbox > div > div > div {
        border-radius: 8px;
        border: 1px solid rgba(255, 255, 255, 0.2);
        background: rgba(45, 45, 45, 0.8);
        color: #f5f5f7;
    }

    /* Info boxes */
    div[data-testid="stAlert"] {
        background: rgba(10, 132, 255, 0.15);
        border: 1px solid rgba(10, 132, 255, 0.3);
        border-radius: 12px;
        padding: 1rem;
        color: #f5f5f7;
    }

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(45, 45, 45, 0.8);
        border-radius: 12px;
        padding: 4px;
        backdrop-filter: blur(10px);
    }

    .stTabs [data-baseweb="tab"] {
        height: 48px;
        border-radius: 8px;
        padding: 0 1.5rem;
        font-weight: 500;
        color: #a1a1a6;
        border: none;
        background: transparent;
        transition: all 0.2s ease;
    }

    .stTabs [aria-selected="true"] {
        background: #0A84FF;
        color: white;
        box-shadow: 0 2px 8px rgba(10, 132, 255, 0.3);
    }

    /* Chat messages */
    .stChatMessage {
        background: rgba(45, 45, 45, 0.8);
        border-radius: 12px;
        padding: 1rem;
        margin: 0.5rem 0;
        border: 1px solid rgba(255, 255, 255, 0.1);
        backdrop-filter: blur(10px);
    }

    /* Expander */
    .streamlit-expanderHeader {
        background: rgba(45, 45, 45, 0.8);
        border-radius: 8px;
        border: 1px solid rgba(255, 255, 255, 0.1);
        font-weight: 500;
        color: #f5f5f7;
    }

    /* Dataframe styling */
    .stDataFrame {
        background: rgba(45, 45, 45, 0.8);
        border-radius: 8px;
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* Responsive design */
    @media (max-width: 768px) {
        .main .block-container {
            padding-left: 1rem;
            padding-right: 1rem;
        }

        h1 {
            font-size: 2rem;
        }

        h2 {
            font-size: 1.5rem;
        }
    }
    </style>
    """, unsafe_allow_html=True)

def check_dependencies() -> Dict[str, bool]:
    """Check if required dependencies are installed"""
    dependencies = {}

    try:
        import openai
        dependencies["openai"] = True
    except ImportError:
        dependencies["openai"] = False

    try:
        import anthropic
        dependencies["anthropic"] = True
    except ImportError:
        dependencies["anthropic"] = False

    try:
        import whisper
        dependencies["whisper"] = True
    except ImportError:
        dependencies["whisper"] = False

    try:
        import sounddevice
        dependencies["sounddevice"] = True
    except ImportError:
        dependencies["sounddevice"] = False

    try:
        import streamlit
        dependencies["streamlit"] = True
    except ImportError:
        dependencies["streamlit"] = False

    return dependencies