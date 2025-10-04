import json
import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple
import openai
import anthropic
import google.generativeai as genai

class DebateEngine:
    def __init__(self, api_provider: str = "openai", api_key: Optional[str] = None):
        self.api_provider = api_provider.lower()
        self.conversation_history = []
        self.current_topic = None
        self.round_count = 0
        self.user_score = {"clarity": 0, "persuasiveness": 0, "structure": 0, "evidence": 0}

        if api_key:
            if self.api_provider == "openai":
                openai.api_key = api_key
                self.client = openai.OpenAI(api_key=api_key)
            elif self.api_provider == "anthropic":
                self.client = anthropic.Anthropic(api_key=api_key)
            elif self.api_provider == "gemini":
                genai.configure(api_key=api_key)
                self.client = genai.GenerativeModel('models/gemini-2.0-flash')
        else:
            if self.api_provider == "openai":
                self.client = openai.OpenAI()
            elif self.api_provider == "anthropic":
                self.client = anthropic.Anthropic()
            elif self.api_provider == "gemini":
                self.client = genai.GenerativeModel('models/gemini-2.0-flash')

    def start_debate(self, topic: str, user_position: str = "") -> str:
        """Initialize a new debate with a given topic"""
        self.current_topic = topic
        self.round_count = 0
        self.conversation_history = []
        self.user_score = {"clarity": 0, "persuasiveness": 0, "structure": 0, "evidence": 0}

        system_prompt = f"""You are an expert debate opponent and coach. Your role is to:
1. Challenge the user's arguments on the topic: "{topic}"
2. Present counter-arguments with facts and evidence
3. Push the user to think deeper and defend their position
4. Be respectful but intellectually rigorous
5. After each exchange, provide constructive feedback

The user's initial position: {user_position if user_position else "Not specified yet"}

Start by presenting a strong opening argument that challenges their position or asks them to clarify their stance. Keep your response to 2-3 paragraphs maximum."""

        if self.api_provider == "openai":
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Let's debate: {topic}"}
                ],
                max_tokens=300,
                temperature=0.7
            )
            ai_response = response.choices[0].message.content
        elif self.api_provider == "anthropic":
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=300,
                messages=[
                    {"role": "user", "content": f"{system_prompt}\n\nLet's debate: {topic}"}
                ]
            )
            ai_response = response.content[0].text
        else:  # gemini
            full_prompt = f"{system_prompt}\n\nLet's debate: {topic}"
            response = self.client.generate_content(
                full_prompt,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=300,
                    temperature=0.7
                )
            )
            ai_response = response.text

        self.conversation_history.append({
            "role": "ai",
            "content": ai_response,
            "timestamp": datetime.now().isoformat(),
            "round": self.round_count
        })

        return ai_response

    def respond_to_user(self, user_argument: str) -> Tuple[str, Dict]:
        """Process user's argument and return AI response with feedback"""
        self.round_count += 1

        self.conversation_history.append({
            "role": "user",
            "content": user_argument,
            "timestamp": datetime.now().isoformat(),
            "round": self.round_count
        })

        # Create context from conversation history
        context = "\n".join([
            f"{msg['role'].upper()}: {msg['content']}"
            for msg in self.conversation_history[-6:]  # Last 6 messages for context
        ])

        prompt = f"""Topic: {self.current_topic}

Previous conversation:
{context}

The user just said: "{user_argument}"

Respond as a skilled debate opponent by:
1. Acknowledging any strong points they made
2. Presenting a counter-argument with specific facts or examples
3. Asking a challenging follow-up question
4. Keep it conversational but intellectually rigorous

Then provide feedback on their argument in this format:
FEEDBACK:
- Clarity (1-10): [score] - [brief explanation]
- Persuasiveness (1-10): [score] - [brief explanation]
- Structure (1-10): [score] - [brief explanation]
- Evidence (1-10): [score] - [brief explanation]
- Overall suggestion: [one specific improvement tip]

Keep your response under 250 words total."""

        if self.api_provider == "openai":
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=400,
                temperature=0.7
            )
            ai_response = response.choices[0].message.content
        elif self.api_provider == "anthropic":
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=400,
                messages=[{"role": "user", "content": prompt}]
            )
            ai_response = response.content[0].text
        else:  # gemini
            response = self.client.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    max_output_tokens=400,
                    temperature=0.7
                )
            )
            ai_response = response.text

        # Parse feedback scores
        feedback = self._parse_feedback(ai_response)

        self.conversation_history.append({
            "role": "ai",
            "content": ai_response,
            "timestamp": datetime.now().isoformat(),
            "round": self.round_count,
            "feedback": feedback
        })

        return ai_response, feedback

    def _parse_feedback(self, response: str) -> Dict:
        """Extract feedback scores from AI response"""
        feedback = {"clarity": 5, "persuasiveness": 5, "structure": 5, "evidence": 5, "suggestion": ""}

        if "FEEDBACK:" in response:
            feedback_section = response.split("FEEDBACK:")[1]

            for line in feedback_section.split('\n'):
                if "Clarity" in line and "(" in line:
                    try:
                        score = int(line.split("):")[0].split("(")[1].split("-")[0].strip())
                        feedback["clarity"] = min(10, max(1, score))
                    except:
                        pass
                elif "Persuasiveness" in line and "(" in line:
                    try:
                        score = int(line.split("):")[0].split("(")[1].split("-")[0].strip())
                        feedback["persuasiveness"] = min(10, max(1, score))
                    except:
                        pass
                elif "Structure" in line and "(" in line:
                    try:
                        score = int(line.split("):")[0].split("(")[1].split("-")[0].strip())
                        feedback["structure"] = min(10, max(1, score))
                    except:
                        pass
                elif "Evidence" in line and "(" in line:
                    try:
                        score = int(line.split("):")[0].split("(")[1].split("-")[0].strip())
                        feedback["evidence"] = min(10, max(1, score))
                    except:
                        pass
                elif "suggestion:" in line.lower():
                    feedback["suggestion"] = line.split(":")[-1].strip()

        return feedback

    def get_debate_summary(self) -> Dict:
        """Generate a summary of the debate performance"""
        if not self.conversation_history:
            return {"error": "No debate history available"}

        # Calculate average scores
        all_feedback = [msg.get("feedback", {}) for msg in self.conversation_history if msg.get("feedback")]

        if not all_feedback:
            return {"error": "No feedback available"}

        avg_scores = {}
        for category in ["clarity", "persuasiveness", "structure", "evidence"]:
            scores = [feedback.get(category, 0) for feedback in all_feedback if feedback.get(category, 0) > 0]
            avg_scores[category] = round(sum(scores) / len(scores), 1) if scores else 0

        return {
            "topic": self.current_topic,
            "rounds": self.round_count,
            "average_scores": avg_scores,
            "total_score": round(sum(avg_scores.values()) / len(avg_scores), 1),
            "conversation_history": self.conversation_history
        }

    def save_transcript(self, filename: Optional[str] = None) -> str:
        """Save the debate transcript to a file"""
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_topic = "".join(c for c in self.current_topic[:30] if c.isalnum() or c in (' ', '-', '_')).rstrip()
            filename = f"debate_{safe_topic}_{timestamp}.json"

        filepath = os.path.join("data", "transcripts", filename)

        summary = self.get_debate_summary()

        with open(filepath, 'w') as f:
            json.dump(summary, f, indent=2)

        return filepath