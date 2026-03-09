# 📸 ContentAI — AI-Based Instagram Content Generator

> An AI-powered web app that generates Instagram captions, hashtags, and CTAs using prompt engineering — with persona-based tone control and audience targeting.

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=flat-square&logo=python)
![Flask](https://img.shields.io/badge/Flask-3.0+-black?style=flat-square&logo=flask)
![Groq](https://img.shields.io/badge/Groq-LLaMA_3.3_70B-orange?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

---

## 📋 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Project Structure](#-project-structure)
- [Installation & Setup](#-installation--setup)
- [How to Get a Groq API Key](#-how-to-get-a-groq-api-key)
- [How It Works](#-how-it-works)
- [Prompt Engineering Deep Dive](#-prompt-engineering-deep-dive)
- [Feature 1: Tone & Persona Selector](#-feature-1-tone--persona-selector)
- [Feature 2: Audience Targeting](#-feature-2-audience-targeting)
- [API Endpoints](#-api-endpoints)
- [Working Flow Diagram](#-working-flow-diagram)
- [Sample Prompts to Test](#-sample-prompts-to-test)
- [Output Format](#-output-format)
- [Environment Variables](#-environment-variables)

---

## 🌟 Overview

**ContentAI** is a Flask-based web application that uses the **Groq API** (LLaMA models) to generate structured Instagram content from a simple conversational interface.

The app demonstrates advanced **prompt engineering** techniques:
- Layered prompt construction (role + persona + audience + constraints + format)
- Session-aware refinement (edits existing content instead of regenerating)
- Vision-based content generation from uploaded images
- Tone injection via system-level persona prefixes
- Audience-aware vocabulary and hashtag targeting

The user simply describes their Instagram post idea in plain language, and the AI returns a ready-to-post caption, 5 relevant hashtags, and a call-to-action — all shaped by the selected persona and target audience.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🎭 **Tone & Persona Selector** | 6 writing styles injected as system-level prompt prefixes |
| 🎯 **Audience Targeting** | 6 audience profiles that shape vocabulary, tone, and hashtags |
| 💬 **Chat-based generation** | First message generates content; follow-ups refine it |
| 📸 **Image-aware content** | Upload a photo and the vision model generates matched content |
| ✏️ **Smart refinement** | Edits existing content in-place without regenerating from scratch |
| 🔒 **Session-based state** | Persona, audience, and last content stored across messages |
| 🎨 **Pastel UI** | Beautiful light-themed interface with animations |

---

## 🛠 Tech Stack

| Layer | Technology |
|---|---|
| **Backend** | Python 3.10+, Flask 3.0 |
| **AI API** | Groq (fast LLaMA inference) |
| **Text Model** | `llama-3.3-70b-versatile` |
| **Vision Model** | `meta-llama/llama-4-maverick-17b-128e-instruct` |
| **Image Processing** | Pillow (PIL) |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript |
| **Fonts** | Fraunces (headings) + DM Sans (body) |
| **Session** | Flask server-side sessions |
| **Config** | python-dotenv (.env file) |

---

## 📁 Project Structure

```
INSTAGRAM-CONTENT-GENERATER-main/
│
├── app.py                  ← Flask backend (all logic + prompt engineering)
├── requirements.txt        ← Python dependencies
├── .env                    ← Your API keys (create this yourself)
│
└── templates/
    └── index.html          ← Full frontend (UI + JavaScript)
```

---

## 🚀 Installation & Setup

### 1. Clone or Download the Project

```bash
# If using git
git clone <your-repo-url>
cd INSTAGRAM-CONTENT-GENERATER-main

# Or just unzip the downloaded folder and navigate into it
cd INSTAGRAM-CONTENT-GENERATER-main
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

If you face issues, try:

```bash
python -m pip install -r requirements.txt
# or
pip3 install -r requirements.txt
```

### 3. Create the `.env` File

In the root of the project folder, create a file named `.env`:

```
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxx
FLASK_SECRET_KEY=your-secret-key-here
```

### 4. Run the App

```bash
python app.py
```

### 5. Open in Browser

```
http://localhost:5000
```

---

## 🔑 How to Get a Groq API Key

1. Go to **[console.groq.com](https://console.groq.com)** and sign up (free)
2. In the left sidebar, click **"API Keys"**
3. Click **"Create API Key"** → give it a name → click **"Submit"**
4. **Copy the key immediately** (shown only once — starts with `gsk_`)
5. Paste it in your `.env` file as `GROQ_API_KEY=gsk_...`

> ✅ The free tier gives generous rate limits — more than enough for this project.

---

## ⚙️ How It Works

### The 3 Paths

Every message you send is routed through one of three paths in `app.py`:

```
Incoming Request
       │
       ├── Image uploaded?          → IMAGE GENERATION  (Vision model)
       │
       ├── No image + no prior      → TEXT GENERATION   (LLaMA 70B)
       │   content in session
       │
       └── No image + prior         → REFINEMENT        (LLaMA 70B, temp 0.4)
           content in session
```

### Path 1 — Text Generation
- Triggered by your **first message** in a new chat
- Builds a full layered prompt (persona + role + audience + constraints + format)
- Calls `llama-3.3-70b-versatile` with `temperature=0.7`
- Saves the result and your persona/audience to the Flask session

### Path 2 — Image Generation
- Triggered whenever you **upload an image** (with or without text)
- Encodes the image to Base64, resizes to max 1024×1024
- Calls the vision model `llama-4-maverick-17b` with image + prompt
- Saves result to session just like text generation

### Path 3 — Refinement
- Triggered by **every follow-up message** after the first generation
- Retrieves the last generated content from the session
- Builds a refinement prompt: existing content + your edit instruction + persona + audience
- Uses `temperature=0.4` (lower = more careful, conservative edits)
- Replaces the session content with the refined version

---

## 🧠 Prompt Engineering Deep Dive

The entire intelligence of this project lives in how prompts are assembled. There are **3 distinct prompt builders** in `app.py`:

### Prompt Structure (Generation)

```
┌─────────────────────────────────────────┐
│  LAYER 1: Persona Prefix                │  ← Feature 1 (e.g. "write with dry humor...")
│  LAYER 2: Role & Context                │  ← "You are a social media content creator..."
│  LAYER 3: User Request                  │  ← What the user typed
│  LAYER 4: Audience Targeting Block      │  ← Feature 2 (e.g. "Gen Z, ages 16-26...")
│  LAYER 5: Constraints                   │  ← word limits, emoji rules, hashtag count
│  LAYER 6: Output Format                 │  ← "Caption:\n...\nHashtags:\n..."
└─────────────────────────────────────────┘
```

### Prompt Structure (Refinement)

```
┌─────────────────────────────────────────┐
│  Role: "You are an AI content EDITOR"   │
│  Persona Note: maintain this style...   │  ← Re-injected from session
│  Audience Note: keep this audience...   │  ← Re-injected from session
│  Existing Content (from session)        │
│  User's Modification Instruction        │
│  Constraints: preserve format           │
└─────────────────────────────────────────┘
```

The key distinction: **generation** uses `temperature=0.7` (creative), **refinement** uses `temperature=0.4` (precise edits).

---

## 🎭 Feature 1: Tone & Persona Selector

Six writing personas are available. Each one injects a **system-level prompt prefix** that completely changes the AI's voice — without changing anything else.

| Persona | Prompt Injection Summary |
|---|---|
| ✦ **Default** | No prefix — standard professional tone |
| 💎 **Luxury** | Aspirational, exclusive, sophisticated language. Evoke desire and status. |
| 😂 **Funny** | Sharp wit, dry humor, light sarcasm. Clever without being try-hard. |
| 🔥 **Motivational** | Bold, empowering, action-driven. Strong verbs. Fired-up energy. |
| 🤍 **Minimalist** | Short sentences. Say more with less. Calm, poetic, intentional. |
| 📖 **Storyteller** | Hook → narrative arc → transformation. Draw the reader into a moment. |

**Example — same post idea, different personas:**

> Post idea: *"Morning coffee caption"*

- **Funny:** *"ok but why does coffee hit different on mondays lol ☕ suddenly i'm a functional human again"*
- **Luxury:** *"The ritual begins. Single-origin, slow-poured, savoured in silence. This is how mornings should feel."*
- **Minimalist:** *"Just coffee. Just this. ☕"*

---

## 🎯 Feature 2: Audience Targeting

Six audience profiles are available. Each one injects an **audience awareness block** into the prompt that adjusts vocabulary, slang, pain points, aspirations, and hashtag strategy.

| Audience | Targeting Summary |
|---|---|
| 🌐 **General** | No specific targeting — broad Instagram users |
| ✌️ **Gen Z** | Casual, lowercase, internet culture, authenticity, FOMO, self-expression |
| 💼 **Millennials** | Warm + polished, work-life balance, self-improvement, nostalgia |
| 🏢 **Professionals** | Confident, value-driven, leadership, productivity, authority |
| 💪 **Fitness** | Energetic, body-positive, consistency, progress over perfection |
| 👶 **Moms** | Warm, relatable, unfiltered, parenting wins/struggles, self-care |

**Example — same persona, different audiences:**

> Persona: Motivational | Post: *"Monday morning coffee"*

- **Gen Z:** *"no excuses, just coffee and chaos ☕ monday won't know what hit it"*
- **Professionals:** *"The week belongs to those who show up. Fuel up, focus in, and lead."*
- **Moms:** *"That first sip before the kids wake up? That's called survival. You've got this, mama. ☕"*

---

## 🔌 API Endpoints

### `GET /`
Serves the main HTML page.

---

### `POST /chat`

Main endpoint for all AI interactions.

**Request Body:**
```json
{
  "message": "Fun caption for a beach sunset photo",
  "persona": "storyteller",
  "audience": "millennials",
  "image": "base64-encoded-image-string-optional"
}
```

**Response:**
```json
{
  "success": true,
  "content": "Caption:\n...\n\nHashtags:\n...\n\nCall To Action:\n...",
  "mode": "text_generation"
}
```

`mode` can be: `text_generation`, `image_generation`, or `refinement`

---

### `POST /clear`

Clears the session (resets last content, persona, and audience).

**Response:**
```json
{ "success": true }
```

---

## 🗺 Working Flow Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         BROWSER (UI)                            │
│                                                                 │
│  1. User selects Persona & Audience                             │
│  2. User types message (or uploads image)                       │
│  3. JavaScript sends POST /chat with:                           │
│     { message, persona, audience, image? }                      │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FLASK (app.py)                             │
│                                                                 │
│  Decision Router:                                               │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ image in request?    → IMAGE GENERATION path             │   │
│  │ no session content?  → TEXT GENERATION path              │   │
│  │ session has content? → REFINEMENT path                   │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  Prompt Builder:                                                │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Layer 1: Persona Prefix  (Feature 1)                     │   │
│  │ Layer 2: Role & Context                                  │   │
│  │ Layer 3: User Message                                    │   │
│  │ Layer 4: Audience Block  (Feature 2)                     │   │
│  │ Layer 5: Constraints     (150 words, 5 hashtags, 1 CTA)  │   │
│  │ Layer 6: Output Format   (Caption / Hashtags / CTA)      │   │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                 │
│  Saves to session: last_content, persona, audience              │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                        GROQ API                                 │
│                                                                 │
│  Text:  llama-3.3-70b-versatile  (temp 0.7 gen / 0.4 refine)   │
│  Image: llama-4-maverick-17b     (vision model)                 │
│                                                                 │
│  Returns: structured Caption + Hashtags + Call To Action        │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                       BROWSER (UI)                              │
│                                                                 │
│  parseStructuredContent() splits into 3 sections               │
│  Renders each section as a styled card in the chat bubble       │
│  Badge shows: ✨ Generated or ✏️ Refined                        │
│  Context pills update: 🎭 Funny  🎯 Gen Z                       │
└─────────────────────────────────────────────────────────────────┘
```

---

## 🧪 Sample Prompts to Test

### First Message — Generation

```
Fun caption for a morning coffee post, cozy home vibes
```
```
Trendy caption for a sustainable fashion outfit, minimalist style
```
```
Exciting caption for a solo travel adventure in Japan
```
```
Motivational caption for a gym progress photo
```
```
Professional caption for a small business product launch
```

### Follow-up Messages — Refinement

```
Make it shorter
```
```
Add more emojis
```
```
Change the tone to be more funny
```
```
Make the call to action more urgent
```
```
Replace hashtags with more niche ones
```

### Persona + Audience Combos to Try

| Persona | Audience | Post Idea |
|---|---|---|
| 😂 Funny | ✌️ Gen Z | Morning coffee |
| 💎 Luxury | 🏢 Professionals | New watch purchase |
| 🔥 Motivational | 💪 Fitness | Monday gym session |
| 🤍 Minimalist | 💼 Millennials | Weekend hike |
| 📖 Storyteller | 👶 Moms | First day of school |

---

## 📤 Output Format

Every AI response follows this exact structure:

```
Caption:
[Up to 150 words — engaging, persona-styled, audience-aware, with 1-3 emojis]

Hashtags:
[Exactly 5 relevant hashtags targeted to the audience]

Call To Action:
[One clear, compelling CTA]
```

The frontend parses this and renders each section as its own card with a coloured label:
- 🌸 **Caption** — rose label
- 💜 **Hashtags** — lavender label
- 🧡 **Call To Action** — orange label

---

## 🔐 Environment Variables

Create a `.env` file in the project root:

```env
# Required — your Groq API key
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxxxxxxxxx

# Optional — Flask session secret key (change in production)
FLASK_SECRET_KEY=your-random-secret-key-here
```

> ⚠️ Never commit your `.env` file to GitHub. Add it to `.gitignore`.

---

## 📦 Requirements

```
flask>=3.0.0
groq>=0.4.0
python-dotenv>=1.0.0
cryptography>=41.0.0
Pillow>=10.0.0
werkzeug>=3.0.0
```

Install all with:
```bash
pip install -r requirements.txt
```

---

## 🙏 Acknowledgements

- [Groq](https://groq.com) — ultra-fast LLaMA inference API
- [Meta LLaMA](https://llama.meta.com) — open-source language models
- [Flask](https://flask.palletsprojects.com) — lightweight Python web framework
- [Google Fonts](https://fonts.google.com) — Fraunces & DM Sans typefaces

---

*ContentAI — Prompt Engineering Project*
