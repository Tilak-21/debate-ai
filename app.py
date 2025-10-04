import streamlit as st
import os
import time
from datetime import datetime
import json

from debate_engine import DebateEngine
from stt import SpeechToText
from tts import TextToSpeech
from utils import (
    load_flashcards,
    calculate_debate_stats,
    validate_api_keys,
    format_score_display,
    create_practice_suggestions,
    get_transcript_files,
    load_transcript,
    export_transcript_summary,
    setup_streamlit_config,
    check_dependencies
)

def initialize_session_state():
    """Initialize Streamlit session state variables"""
    if 'debate_engine' not in st.session_state:
        st.session_state.debate_engine = None
    if 'stt' not in st.session_state:
        st.session_state.stt = None
    if 'tts' not in st.session_state:
        st.session_state.tts = None
    if 'current_debate_active' not in st.session_state:
        st.session_state.current_debate_active = False
    if 'conversation_history' not in st.session_state:
        st.session_state.conversation_history = []
    if 'audio_enabled' not in st.session_state:
        st.session_state.audio_enabled = False

def setup_sidebar():
    """Setup the sidebar with configuration options"""
    st.sidebar.title("Debate AI Coach")

    # API Configuration
    st.sidebar.subheader("API Configuration")

    api_provider = st.sidebar.selectbox(
        "AI Provider",
        ["Google Gemini (Free)", "OpenAI", "Anthropic"],
        help="Choose your preferred AI provider"
    )

    api_key = st.sidebar.text_input(
        f"{api_provider} API Key",
        type="password",
        help=f"Enter your {api_provider} API key"
    )

    # Show helpful info for Gemini
    if "gemini" in api_provider.lower():
        st.sidebar.info(
            "**Gemini is FREE**\n\n"
            "• 15 requests/minute\n"
            "• 1M tokens/day\n"
            "• Get your free API key at:\n"
            "[aistudio.google.com](https://aistudio.google.com/app/apikey)"
        )

    # Audio Configuration
    st.sidebar.subheader("Audio Settings")

    enable_audio = st.sidebar.checkbox(
        "Enable Voice Features",
        value=st.session_state.audio_enabled,
        help="Enable speech-to-text and text-to-speech"
    )

    if enable_audio:
        whisper_model = st.sidebar.selectbox(
            "Whisper Model",
            ["tiny", "base", "small", "medium", "large"],
            index=1,
            help="Larger models are more accurate but slower"
        )

        tts_engine = st.sidebar.selectbox(
            "TTS Engine",
            ["system", "piper", "elevenlabs"],
            help="Text-to-speech engine"
        )

        if tts_engine == "elevenlabs":
            elevenlabs_key = st.sidebar.text_input(
                "ElevenLabs API Key",
                type="password",
                help="Optional: For higher quality voices"
            )

    # Recording Settings
    if enable_audio:
        st.sidebar.subheader("Recording")
        record_duration = st.sidebar.slider(
            "Recording Duration (seconds)",
            min_value=5,
            max_value=60,
            value=15,
            help="Maximum recording time per response"
        )

    # Initialize engines if configuration is valid
    if api_key:
        if st.session_state.debate_engine is None:
            # Clean up provider name for backend
            provider_name = api_provider.lower()
            if "gemini" in provider_name:
                provider_name = "gemini"
            elif "openai" in provider_name:
                provider_name = "openai"
            elif "anthropic" in provider_name:
                provider_name = "anthropic"

            st.session_state.debate_engine = DebateEngine(
                api_provider=provider_name,
                api_key=api_key
            )

        if enable_audio and st.session_state.stt is None:
            st.session_state.stt = SpeechToText(model_size=whisper_model)
            st.session_state.tts = TextToSpeech(
                tts_engine=tts_engine,
                voice="en_US-lessac-medium" if tts_engine == "piper" else "Alex"
            )
            st.session_state.audio_enabled = True

    return {
        'api_key': api_key,
        'enable_audio': enable_audio,
        'record_duration': record_duration if enable_audio else 15,
        'api_provider': api_provider
    }

def show_dashboard():
    """Show performance dashboard"""
    st.header("Your Debate Performance")

    stats = calculate_debate_stats()

    if stats["total_debates"] == 0:
        st.info("No debates completed yet. Start your first debate to see your progress!")
        return

    # Performance metrics
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric(
            "Total Debates",
            stats["total_debates"],
            help="Number of debates completed"
        )

    with col2:
        st.metric(
            "Average Score",
            f"{stats['average_score']}/10",
            delta=f"{stats['improvement_trend']:+.1f}" if stats['improvement_trend'] != 0 else None,
            help="Your overall average performance"
        )

    with col3:
        st.metric(
            "Best Score",
            f"{stats['best_score']}/10",
            help="Your highest scoring debate"
        )

    with col4:
        st.metric(
            "Total Rounds",
            stats["total_rounds"],
            help="Total debate rounds completed"
        )

    # Progress insights
    st.subheader("Practice Suggestions")

    # Get recent transcript data for suggestions
    transcript_files = get_transcript_files()
    recent_scores = []
    for file in transcript_files[:5]:  # Last 5 debates
        transcript = load_transcript(file)
        if transcript and "average_scores" in transcript:
            recent_scores.append(transcript["average_scores"])

    suggestions = create_practice_suggestions(stats, recent_scores)

    for suggestion in suggestions:
        st.info(f"{suggestion}")

    # Topics practiced
    if stats["topics_practiced"]:
        st.subheader("Topics You've Practiced")
        topics_df = {
            "Topic": stats["topics_practiced"]
        }
        st.dataframe(topics_df, use_container_width=True)

def show_practice_topics():
    """Show available practice topics"""
    st.header("Practice Topics")

    flashcards = load_flashcards()

    if not flashcards:
        st.warning("No practice topics available. Check your flashcards.json file.")
        return

    # Filter by difficulty
    difficulty_filter = st.selectbox(
        "Filter by Difficulty",
        ["All", "easy", "medium", "hard"]
    )

    if difficulty_filter != "All":
        filtered_cards = [card for card in flashcards if card.get("difficulty") == difficulty_filter]
    else:
        filtered_cards = flashcards

    # Display topics
    for card in filtered_cards:
        with st.expander(f"{card['topic']} ({card.get('difficulty', 'medium').title()})"):
            st.write(f"**Category:** {card.get('category', 'General')}")
            st.write(f"**Context:** {card.get('context', 'No context provided')}")

            if st.button(f"Start Debate", key=f"debate_{card['id']}"):
                st.session_state.selected_topic = card['topic']
                st.session_state.topic_context = card.get('context', '')
                st.rerun()

def show_debate_interface(config):
    """Show the main debate interface"""
    if not config['api_key']:
        st.warning("Please enter your API key in the sidebar to start debating.")
        return

    st.header("Debate Arena")

    # Topic selection
    if 'selected_topic' not in st.session_state:
        st.subheader("Choose Your Topic")

        # Quick topic input
        custom_topic = st.text_input(
            "Enter a custom debate topic:",
            placeholder="e.g., Should artificial intelligence replace human teachers?"
        )

        if st.button("Start Custom Debate") and custom_topic:
            st.session_state.selected_topic = custom_topic
            st.session_state.topic_context = ""
            st.rerun()

        st.write("Or select from practice topics in the **Practice Topics** tab.")
        return

    # Active debate interface
    topic = st.session_state.selected_topic
    st.subheader(f"Debating: {topic}")

    if st.button("🔄 Change Topic"):
        if 'selected_topic' in st.session_state:
            del st.session_state.selected_topic
        if 'topic_context' in st.session_state:
            del st.session_state.topic_context
        st.session_state.current_debate_active = False
        st.session_state.conversation_history = []
        st.rerun()

    # Start debate if not active
    if not st.session_state.current_debate_active:
        if st.button("Start Debate"):
            with st.spinner("AI opponent is preparing..."):
                initial_response = st.session_state.debate_engine.start_debate(
                    topic,
                    st.session_state.get('topic_context', '')
                )

                st.session_state.conversation_history = [
                    {"role": "ai", "content": initial_response, "timestamp": datetime.now()}
                ]
                st.session_state.current_debate_active = True

                # Play AI response if audio enabled
                if config['enable_audio'] and st.session_state.tts:
                    with st.spinner("Playing AI response..."):
                        st.session_state.tts.speak(initial_response)

                st.rerun()
        return

    # Display conversation history
    st.subheader("Debate Conversation")

    for message in st.session_state.conversation_history:
        if message["role"] == "ai":
            with st.chat_message("assistant"):
                st.write(message["content"])
                if "feedback" in message:
                    with st.expander("Your Performance Feedback"):
                        feedback = message["feedback"]
                        st.write(format_score_display(feedback))
                        if feedback.get("suggestion"):
                            st.info(f"{feedback['suggestion']}")
        else:
            with st.chat_message("user"):
                st.write(message["content"])

    # User input section
    st.subheader("Your Response")

    input_method = st.radio(
        "Input Method",
        ["Text", "Voice"] if config['enable_audio'] else ["Text"],
        horizontal=True
    )

    user_response = ""

    if input_method == "Text":
        user_response = st.text_area(
            "Enter your argument:",
            height=150,
            placeholder="Present your argument with evidence and reasoning..."
        )

        submit_button = st.button("Submit Response", type="primary")

    else:  # Voice input
        col1, col2 = st.columns([1, 2])

        with col1:
            if st.button("Start Recording", type="primary"):
                with st.spinner(f"Recording for {config['record_duration']} seconds..."):
                    try:
                        user_response = st.session_state.stt.record_and_transcribe(
                            duration=config['record_duration']
                        )
                        st.success("Recording completed!")
                    except Exception as e:
                        st.error(f"Recording failed: {e}")
                        user_response = ""

        with col2:
            if st.button("Test Microphone"):
                with st.spinner("Testing microphone..."):
                    if st.session_state.stt.test_microphone(3):
                        st.success("Microphone working!")
                    else:
                        st.error("Microphone test failed")

        if user_response:
            st.text_area("Transcribed text:", value=user_response, height=100)

        submit_button = st.button("Submit Transcribed Response", type="primary")

    # Process response
    if submit_button and user_response.strip():
        with st.spinner("AI opponent is responding..."):
            try:
                ai_response, feedback = st.session_state.debate_engine.respond_to_user(user_response)

                # Add messages to history
                st.session_state.conversation_history.append({
                    "role": "user",
                    "content": user_response,
                    "timestamp": datetime.now()
                })

                st.session_state.conversation_history.append({
                    "role": "ai",
                    "content": ai_response,
                    "feedback": feedback,
                    "timestamp": datetime.now()
                })

                # Play AI response if audio enabled
                if config['enable_audio'] and st.session_state.tts:
                    # Extract just the debate response (before FEEDBACK section)
                    response_text = ai_response.split("FEEDBACK:")[0].strip()
                    st.session_state.tts.speak(response_text, play_audio=False)

                st.rerun()

            except Exception as e:
                st.error(f"Error processing response: {e}")

    # End debate
    if st.button("End Debate"):
        if st.session_state.conversation_history:
            with st.spinner("Saving debate transcript..."):
                filepath = st.session_state.debate_engine.save_transcript()
                st.success(f"Debate saved to: {filepath}")

        # Reset state
        st.session_state.current_debate_active = False
        st.session_state.conversation_history = []
        if 'selected_topic' in st.session_state:
            del st.session_state.selected_topic
        st.rerun()

def show_history():
    """Show debate history and transcripts"""
    st.header("Debate History")

    transcript_files = get_transcript_files()

    if not transcript_files:
        st.info("No debate history available yet. Complete a debate to see your transcripts here.")
        return

    st.subheader(f"{len(transcript_files)} Debates Completed")

    for filepath in transcript_files:
        transcript = load_transcript(filepath)
        if not transcript:
            continue

        filename = os.path.basename(filepath)
        topic = transcript.get("topic", "Unknown Topic")
        rounds = transcript.get("rounds", 0)
        score = transcript.get("total_score", 0)

        with st.expander(f"{topic} - Score: {score}/10 ({rounds} rounds)"):
            col1, col2 = st.columns([2, 1])

            with col1:
                if "average_scores" in transcript:
                    st.write("**Performance Breakdown:**")
                    st.write(format_score_display(transcript["average_scores"]))

                # Show conversation preview
                if "conversation_history" in transcript:
                    st.write("**Conversation Preview:**")
                    for i, msg in enumerate(transcript["conversation_history"][:4]):  # First 2 exchanges
                        role = "You" if msg["role"] == "user" else "AI"
                        content = msg["content"][:100] + "..." if len(msg["content"]) > 100 else msg["content"]
                        st.write(f"**{role}:** {content}")

                    if len(transcript["conversation_history"]) > 4:
                        st.write("*... and more*")

            with col2:
                # Export options
                export_format = st.selectbox(
                    "Export Format",
                    ["text", "json"],
                    key=f"export_{filename}"
                )

                if st.button("Download", key=f"download_{filename}"):
                    exported = export_transcript_summary(transcript, export_format)

                    st.download_button(
                        label=f"Save as {export_format.upper()}",
                        data=exported,
                        file_name=f"{filename.replace('.json', '')}.{export_format}",
                        mime="text/plain" if export_format == "text" else "application/json",
                        key=f"save_{filename}"
                    )

def main():
    """Main application function"""
    setup_streamlit_config()
    initialize_session_state()

    # Check dependencies
    deps = check_dependencies()
    missing_deps = [dep for dep, installed in deps.items() if not installed]

    if missing_deps:
        st.error(f"Missing dependencies: {', '.join(missing_deps)}")
        st.write("Please install missing dependencies:")
        st.code("pip install -r requirements.txt")
        return

    # Setup sidebar
    config = setup_sidebar()

    # Main content tabs
    tab1, tab2, tab3, tab4 = st.tabs(["Debate", "Practice Topics", "Dashboard", "History"])

    with tab1:
        show_debate_interface(config)

    with tab2:
        show_practice_topics()

    with tab3:
        show_dashboard()

    with tab4:
        show_history()

    # Footer
    st.markdown("---")
    st.markdown(
        "**Debate AI Coach** - Practice debates, improve your arguments, track your progress."
    )

if __name__ == "__main__":
    main()