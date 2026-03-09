"""
AI-Based Instagram Content Creator - Flask Backend (Chatbot)
============================================================
PROMPT ENGINEERING: Single chat interface. Backend decides whether the user
message triggers GENERATION (first message / after "new chat") or REFINEMENT
(edit existing content). Refinement uses a structured prompt so the AI edits
in place and does NOT regenerate from scratch.
"""

import os
import base64
from io import BytesIO
from flask import Flask, request, jsonify, render_template, session
from groq import Groq
from dotenv import load_dotenv
from PIL import Image
import re

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-in-production")

# ---------------------------------------------------------------------------
# PROMPT ENGINEERING: Configuration
# ---------------------------------------------------------------------------
WORD_LIMITS = {
    "caption": 150,
    "hashtags": 30,
    "reel_idea": 100,
}
DEFAULT_EMOJI_RULE = "Use 1-3 relevant emojis to enhance readability."
DEFAULT_CTA_RULE = "Include one clear call-to-action (e.g., double-tap, comment, follow)."
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
PERSONA_PROMPTS = {
    "default": (
        "Write in a clear, engaging social media voice that is natural and authentic. "
        "Avoid generic filler language."
    ),
    "luxury_brand": (
        "Use aspirational, exclusive language. Evoke desire, elegance, and sophistication."
    ),
    "funny_sarcastic": (
        "Write with dry humor, light sarcasm, and wit. Avoid cliches and forced jokes."
    ),
    "motivational_coach": (
        "Be bold, empowering, and action-driven. Use strong verbs and confident phrasing."
    ),
    "minimalist_aesthetic": (
        "Keep the writing minimal, clean, and intentional. Use concise sentences and calm tone."
    ),
}


def build_style_context(persona="default", audience=""):
    """Build prompt layer for persona voice + audience targeting."""
    persona_key = (persona or "default").strip().lower()
    persona_instruction = PERSONA_PROMPTS.get(persona_key, PERSONA_PROMPTS["default"])
    audience_name = (audience or "").strip()

    style_lines = [
        "STYLE LAYER:",
        f"- Persona voice: {persona_instruction}",
    ]
    if audience_name:
        style_lines.extend([
            f"- Target audience: {audience_name}",
            "- Match vocabulary, phrasing, and slang appropriate for that audience.",
            "- Reference audience-specific pain points and aspirations when relevant.",
            "- Adapt hashtag strategy to what this audience actually searches.",
        ])
    else:
        style_lines.append("- Target audience: General Instagram users.")
    return "\n".join(style_lines)


def get_groq_client():
    """Initialize Groq client. API key from .env or GROQ_API_KEY."""
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not set. Add it to .env or environment.")
    return Groq(api_key=api_key)


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def encode_image_to_base64(image_file):
    """Convert uploaded image to base64 string."""
    try:
        image = Image.open(image_file)
        # Convert to RGB if necessary (for PNG with transparency)
        if image.mode in ('RGBA', 'LA', 'P'):
            image = image.convert('RGB')
        
        # Resize if too large (max 1024x1024 for vision models)
        max_size = (1024, 1024)
        image.thumbnail(max_size, Image.Resampling.LANCZOS)
        
        # Save to bytes and encode
        buffer = BytesIO()
        image.save(buffer, format='JPEG', quality=85)
        buffer.seek(0)
        return base64.b64encode(buffer.read()).decode('utf-8')
    except Exception as e:
        raise ValueError(f"Image processing error: {str(e)}")


# ---------------------------------------------------------------------------
# EXAMPLE PROMPT 1: Generation (used when there is no previous content in session)
# Structure: ROLE → TASK → USER REQUEST (single message) → CONSTRAINTS → FORMAT
# The user types one message describing what they want; we wrap it in this template.
# ---------------------------------------------------------------------------
def build_generation_prompt_from_message(user_message, persona="default", audience=""):
    """
    Build generation prompt from a single conversational user message.
    Example user message: "Write a fun caption for coffee lovers, young professionals"
    """
    role_and_context = (
        "You are a professional social media content creator. "
        "You create engaging Instagram content that resonates with target audiences. "
        "Your content always includes compelling captions, relevant hashtags, and clear calls to action."
    )
    style_context = build_style_context(persona, audience)
    user_request = f"USER REQUEST:\n{user_message}"
    constraints = (
        "- Caption: Maximum 150 words, engaging and conversational\n"
        "- Hashtags: Exactly 5 relevant hashtags\n"
        "- Call to Action: One clear, compelling CTA\n"
        "- Use 1-3 relevant emojis to enhance readability\n"
        "- Tone: Engaging, authentic, and platform-appropriate"
    )
    format_instruction = (
        "OUTPUT FORMAT (strictly follow this structure):\n"
        "Caption:\n"
        "[Your engaging caption here]\n\n"
        "Hashtags:\n"
        "[5 relevant hashtags]\n\n"
        "Call To Action:\n"
        "[One clear call to action]"
    )
    return (
        f"{role_and_context}\n\n"
        f"{style_context}\n\n"
        f"{user_request}\n\n"
        f"CONSTRAINTS:\n{constraints}\n\n"
        f"{format_instruction}"
    )


# ---------------------------------------------------------------------------
# VISION MODEL PROMPT: Image to structured Instagram content
# Analyzes image and generates caption, hashtags, and CTA
# ---------------------------------------------------------------------------
def build_vision_prompt_from_image(user_message="", persona="default", audience=""):
    """
    Build vision prompt for analyzing uploaded image and generating Instagram content.
    """
    role_and_context = (
        "You are a professional social media content creator and visual analyst. "
        "Analyze the uploaded image and create engaging Instagram content that captures "
        "the essence of what's shown. Your content should feel authentic and compelling."
    )
    analysis_task = (
        "TASK: Analyze the uploaded image and create Instagram content. "
        "Focus on: 1) What's happening in the image, 2) The mood/vibe, "
        "3) Key elements that would resonate with Instagram users, 4) Storytelling potential."
    )
    style_context = build_style_context(persona, audience)
    user_context = f"USER CONTEXT:\n{user_message}" if user_message else "USER CONTEXT:\nNo specific instructions - analyze the image naturally."
    constraints = (
        "- Caption: Maximum 150 words, descriptive and engaging\n"
        "- Hashtags: Exactly 5 relevant hashtags based on image content\n"
        "- Call to Action: One clear, relevant CTA related to the image\n"
        "- Use 1-3 relevant emojis that match the image mood\n"
        "- Tone: Authentic, engaging, and visually-aware"
    )
    format_instruction = (
        "OUTPUT FORMAT (strictly follow this structure):\n"
        "Caption:\n"
        "[Your engaging caption based on the image]\n\n"
        "Hashtags:\n"
        "[5 relevant hashtags based on image content]\n\n"
        "Call To Action:\n"
        "[One clear call to action related to the image]"
    )
    return (
        f"{role_and_context}\n\n"
        f"{analysis_task}\n\n"
        f"{style_context}\n\n"
        f"{user_context}\n\n"
        f"CONSTRAINTS:\n{constraints}\n\n"
        f"{format_instruction}"
    )


# ---------------------------------------------------------------------------
# EXAMPLE PROMPT 2: Refinement (used when session already has last_content)
# CRITICAL: We pass EXISTING content + user's modification. We explicitly
# instruct the model to EDIT, not rewrite from scratch.
# ---------------------------------------------------------------------------
def build_refinement_prompt(
    current_content,
    refinement_instruction,
    content_type="caption",
    persona="default",
    audience="",
):
    """
    Build refinement prompt: edit existing structured content per user instruction.
    Used for all follow-up messages after the first generation.
    """
    role_and_task = (
        "You are an AI content editor. Your task is to EDIT and REFINE the following "
        "existing Instagram content based on the user's modification instruction. "
        "You must CHANGE the existing text; do NOT generate completely new content from scratch. "
        "Preserve the core message and theme unless the instruction says otherwise. "
        "Always maintain the structured format with Caption, Hashtags, and Call To Action sections."
    )
    existing_block = (
        "EXISTING CONTENT TO EDIT:\n---\n"
        f"{current_content}\n---"
    )
    style_context = build_style_context(persona, audience)
    user_instruction = f"USER'S MODIFICATION INSTRUCTION:\n{refinement_instruction}"
    constraints = (
        "- Keep caption within 150 words\n"
        "- Maintain exactly 5 hashtags\n"
        "- Keep one clear call to action\n"
        "- Preserve the structured format (Caption:, Hashtags:, Call To Action:)\n"
        "- Output must remain Instagram-ready (no meta-commentary)"
    )
    format_instruction = (
        "Output ONLY the refined content in the same structured format. "
        "No explanations—just the final edited content with the three sections."
    )
    return (
        f"{role_and_task}\n\n{style_context}\n\n{existing_block}\n\n{user_instruction}\n\n"
        f"CONSTRAINTS:\n{constraints}\n\nFORMAT: {format_instruction}"
    )


@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Backend decides: generation vs refinement, text vs image
# - Image uploaded at any time → GENERATE from image (new content)
# - Text only + no previous content → GENERATE from text (new content)  
# - Text only + previous content → REFINEMENT (edit existing content)
# ---------------------------------------------------------------------------
@app.route("/chat", methods=["POST"])
def chat():
    """
    Single endpoint for chat. Request: { "message": "...", "image": "base64..." }.
    Logic: Image always generates new content. Text refines if previous content exists.
    """
    data = request.get_json() or {}
    user_message = (data.get("message") or "").strip()
    image_data = data.get("image")
    persona = (data.get("persona") or "default").strip().lower()
    audience = (data.get("audience") or "").strip()
    
    # Validate input
    if not user_message and not image_data:
        return jsonify({"success": False, "error": "Either message or image is required."}), 400

    # Session state: last content and type (for refinement)
    last_content = session.get("last_content")
    last_content_type = session.get("last_content_type", "structured")

    try:
        client = get_groq_client()
        
        if image_data:
            # --- IMAGE GENERATION PATH (always generates new content) ---
            prompt = build_vision_prompt_from_image(user_message, persona, audience)
            
            # Prepare messages for vision model
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_data}"
                            }
                        }
                    ]
                }
            ]
            
            response = client.chat.completions.create(
                model="meta-llama/llama-4-maverick-17b-128e-instruct",  # Full model ID
                messages=messages,
                temperature=0.7,
                max_tokens=800,
            )
            content = (response.choices[0].message.content or "").strip()
            mode = "image_generation"
            
            session["last_content"] = content
            session["last_content_type"] = last_content_type
            return jsonify({
                "success": True,
                "content": content,
                "mode": mode,
            })
        elif not last_content:
            # --- TEXT GENERATION PATH (no previous content) ---
            prompt = build_generation_prompt_from_message(user_message, persona, audience)
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=500,
            )
            content = (response.choices[0].message.content or "").strip()
            mode = "text_generation"
            
            session["last_content"] = content
            session["last_content_type"] = last_content_type
            return jsonify({
                "success": True,
                "content": content,
                "mode": mode,
            })
        else:
            # --- REFINEMENT PATH (text only with previous content) ---
            prompt = build_refinement_prompt(
                last_content, user_message, last_content_type, persona, audience
            )
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.4,
                max_tokens=500,
            )
            refined = (response.choices[0].message.content or "").strip()
            session["last_content"] = refined
            return jsonify({
                "success": True,
                "content": refined,
                "mode": "refinement",
            })
    except ValueError as e:
        return jsonify({"success": False, "error": str(e)}), 500
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/clear", methods=["POST"])
def clear():
    """Clear backend state so the next user message is treated as generation."""
    session.pop("last_content", None)
    session.pop("last_content_type", None)
    return jsonify({"success": True})


if __name__ == "__main__":
    app.run(debug=True, port=5000, host="0.0.0.0")
