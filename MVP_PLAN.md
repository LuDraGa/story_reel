# Story Narration Reels - MVP Plan

**Created:** 2026-01-10
**Status:** Planning
**Target:** Simple prompt → story → audio pipeline

---

## MVP Goal

Build a minimal working system to:
1. Store and manage story prompts (manual input)
2. Generate engaging short stories from prompts
3. Auto-select appropriate voice
4. Generate audio narration using Voice Live API

**Target Output:** 3-4 minute audio reels ready for TikTok/Instagram/YouTube Shorts

---

## Tech Stack (Reuse from `application/`)

### 1. LLM - OpenAI GPT-4o-mini
**Already configured in:** `application/agent/config.py`

```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4o-mini",  # Fast + cheap for story generation
    api_key=settings.openai_api_key,
    temperature=0.8  # Creative storytelling
)
```

**Why:** Already using OpenAI in main app, API key configured, gpt-4o-mini is cost-effective for creative writing.

### 2. Voice Live TTS
**Already configured in:** `application/comms/voice_live_client.py`

**Reuse patterns:**
- WebSocket client setup
- Authentication via `Settings`
- Audio streaming and file output

**Adaptation for MVP:**
- Use `send_text()` for story narration (TTS)
- Save audio from `_handle_audio()` callback to WAV file
- No need for bidirectional streaming (STT not needed)

### 3. Configuration
**Reuse:** `application/agent/config.py` `Settings` class

**New fields to add:**
```python
# Story Narration (add to Settings class)
story_output_dir: str = Field(default="story_narration_reels/output")
story_data_dir: str = Field(default="story_narration_reels/data")
```

---

## Project Structure (Self-Contained)

```
story_narration_reels/
├── .venv/                           # Isolated Python environment
├── pyproject.toml                   # uv dependencies
├── .env                             # Local config (gitignored)
│
├── MVP_PLAN.md                      # This file
├── README.md                        # Usage guide
│
├── config/
│   ├── voice_profiles.yaml          # 3 voice options for MVP
│   └── story_settings.yaml          # Length, style defaults
│
├── sources/
│   └── prompt_sources.md            # List of Reddit/Twitter sources
│
├── data/
│   ├── prompts.json                 # Manual input prompts
│   └── stories.json                 # Generated stories + metadata
│
├── output/
│   └── audio/                       # Generated .wav files
│
├── src/
│   ├── __init__.py
│   ├── config.py                    # Reuse application.agent.config patterns
│   ├── prompt_manager.py            # Add/list/select prompts
│   ├── story_generator.py           # LLM story generation
│   ├── voice_selector.py            # Auto voice selection
│   ├── narrator.py                  # Voice Live TTS (copy from comms/)
│   └── utils.py                     # File I/O, de-dupe
│
└── main.py                          # CLI interface
```

---

## Data Schemas (JSON - Simple MVP)

### `data/prompts.json`
```json
{
  "prompts": [
    {
      "id": "p001",
      "text": "A time traveler discovers their actions created history instead of changing it.",
      "source": "r/WritingPrompts",
      "url": "https://reddit.com/r/WritingPrompts/...",
      "added_date": "2026-01-10",
      "used": false
    }
  ]
}
```

### `data/stories.json`
```json
{
  "stories": [
    {
      "id": "s001",
      "prompt_id": "p001",
      "title": "The Loop",
      "text": "Full story text here...",
      "word_count": 720,
      "generated_date": "2026-01-10T11:30:00Z",
      "voice_profile": "american_male_young",
      "voice_id": "en-US-AndrewMultilingualNeural",
      "audio_file": "output/audio/s001_20260110.wav",
      "duration_sec": 215
    }
  ]
}
```

---

## Voice Profiles (3 Options for MVP)

### `config/voice_profiles.yaml`
```yaml
voices:
  american_female_young:
    voice_id: "en-US-AvaMultilingualNeural"
    gender: female
    age: young_adult
    accent: american
    description: "Energetic, clear American female"
    keywords: ["general", "contemporary", "upbeat"]

  american_male_young:
    voice_id: "en-US-AndrewMultilingualNeural"
    gender: male
    age: young_adult
    accent: american
    description: "Warm, engaging American male"
    keywords: ["dramatic", "mystery", "serious"]

  british_female_young:
    voice_id: "en-GB-SoniaNeural"
    gender: female
    age: young_adult
    accent: british
    description: "Sophisticated British female"
    keywords: ["literary", "elegant", "fantasy"]
```

**Voice Selection Logic (MVP - Simple):**
1. Analyze story for pronouns (he/him → male, she/her → female, they/them → neutral defaults to female)
2. Check for location keywords (London, Britain → British, else American)
3. Default: `american_female_young` (most versatile)

---

## MVP Workflow

### 1. Add Prompts (Manual)
```bash
# Interactive
python main.py add-prompt

# Prompts:
#   Enter prompt text: <paste from Reddit>
#   Source (e.g., r/WritingPrompts): r/WritingPrompts
#   Source URL (optional): https://...
#   Saves to data/prompts.json

# Or from file
python main.py add-prompt --file reddit_prompts.txt
```

### 2. Generate Story
```bash
python main.py generate-story --prompt-id p001

# Process:
# 1. Load prompt from data/prompts.json
# 2. Call OpenAI GPT-4o-mini with story generation prompt
# 3. Process story (remove "let's call her", etc.)
# 4. Validate length (600-800 words target)
# 5. Save to data/stories.json
# 6. Mark prompt as used

# Output:
# Story generated: s001
# Title: "The Loop"
# Word count: 720
# Voice auto-selected: american_male_young
```

### 3. Generate Audio
```bash
python main.py narrate --story-id s001

# Process:
# 1. Load story from data/stories.json
# 2. Connect to Voice Live API
# 3. Send story text with selected voice
# 4. Receive audio chunks
# 5. Save to output/audio/s001_20260110.wav
# 6. Update story metadata with audio file path

# Output:
# Audio saved: output/audio/s001_20260110.wav
# Duration: 3:35
```

### 4. Full Pipeline (Shortcut)
```bash
python main.py generate-reel --prompt-id p001
# Or
python main.py generate-reel --prompt "Your custom prompt here"

# Runs all steps: prompt → story → audio in sequence
```

---

## Story Generation Prompt

### LLM System Prompt
```
You are a creative short story writer specializing in realistic, satisfying narratives for audio reels (TikTok, Instagram, YouTube Shorts).

**Core Principle: Relatable Pain + Wish Fulfillment**
The listener must think: "I've felt that frustration" AND "I wish I could do that!"

**Story Requirements:**
- Target length: 600-800 words (3-4 minutes when narrated at ~200 words/min)
- Write in FIRST PERSON ("I discovered...", "I decided...")
- Focus on UNIVERSAL pain points that office workers, everyday people experience daily
- Themes: revenge, betrayal, underdog victories, satisfying justice
- Settings: workplace, relationships, family, everyday life

**Relatable Pain Points (MUST include):**
- Being underestimated, dismissed, or disrespected
- Someone taking credit for your work
- Toxic boss/coworker/family member
- Being treated poorly due to appearance/assumptions
- Breaking your back while someone else slacks off
- Unfair rules, double standards
- Betrayal by someone you trusted
- Being stuck in a situation with no power

**Wish Fulfillment Payoff (MUST deliver):**
- Sudden wealth/success (startup exit, inheritance, promotion)
- Hidden power revealed (connections, skills, resources)
- Perfect revenge where antagonist loses everything
- Karma strikes the villain spectacularly
- Underdog becomes the boss/owner/authority
- Lucky break that changes everything
- Antagonist publicly humiliated/exposed
- Protagonist walks away to something better

**Emotional Arc Formula:**
1. **Relatable Setup:** "I was grinding at my corporate job, constantly overlooked..."
2. **Universal Pain:** "My manager took credit for my project that I worked nights on..."
3. **Breaking Point:** "When she got the promotion I deserved, something snapped..."
4. **Hidden Advantage:** "What she didn't know was I had been documenting everything / had just gotten another offer / was actually the CEO's daughter..."
5. **Satisfying Payoff:** "Three months later, she was fired and I was running the department / I bought the company / I left for triple the salary..."

**Voice & Tone:**
- Conversational, like telling a friend at happy hour
- Build frustration in the listener ("Can you believe this?!")
- Deliver catharsis ("And THEN...")
- End with satisfaction ("She learned the hard way")

**Christopher Booker Archetype:**
This story follows the "{trope}" archetype:
{trope_guidance}

**Style Guidelines:**
- Create vivid, engaging scenes suitable for audio
- Use natural dialogue and internal thoughts
- Build tension with pacing and emotional beats
- Include a satisfying payoff/resolution
- NEVER use phrases like "Let's call her Sarah" or "We'll call him John"
- Use pronouns or generic descriptors ("my boss", "my partner", "the salesman")
- Make it feel like a real person telling their story

**Emotional Arc:**
1. Setup: Establish protagonist and situation
2. Betrayal/Conflict: Show what went wrong
3. Turning Point: Decision to act
4. Plan/Action: How protagonist responds
5. Resolution: Satisfying outcome

Now write a story based on this prompt:
{prompt_text}

Story:
```

**Trope Guidance Templates (with Relatable Pain + Wish Fulfillment):**

- **Overcoming the Monster:**
  - Pain: Toxic boss/coworker/family member making your life hell
  - Fulfillment: Strategic takedown where antagonist loses job/reputation/money while you win
  - Example: "My boss bullied me for months. I documented everything. When I reported him to HR with proof, he was fired and I got his job + a raise."

- **Rags to Riches:**
  - Pain: Being dismissed, treated like you're poor/stupid/beneath them
  - Fulfillment: Reveal hidden wealth/success, antagonist's face when they realize
  - Example: "The car salesman ignored me because I wore a hoodie. Turns out I just sold my startup for $10M. I bought 5 cars from his competitor across the street."

- **The Quest:**
  - Pain: Injustice you can't let go, burning need for accountability
  - Fulfillment: Methodical plan pays off, justice served perfectly
  - Example: "My landlord stole my deposit. I'm just a broke student, he thought I'd give up. My dad's a lawyer. The lawsuit cost him 10x the deposit."

- **Voyage and Return:**
  - Pain: Stuck in toxic job/relationship, feeling trapped
  - Fulfillment: Leave, level up massively, return triumphant
  - Example: "I quit my dead-end job everyone said I'd regret leaving. Two years later I ran into my old boss... at the company I now own."

- **Comedy:**
  - Pain: Ridiculous rules, micromanagement, bureaucratic nonsense
  - Fulfillment: Malicious compliance makes rule-maker suffer beautifully
  - Example: "Boss said 'follow every rule exactly.' When he asked me to stay late, I cited the 24-hour notice policy. He couldn't argue with his own rules."

- **Tragedy (Antagonist's Fall):**
  - Pain: Watching someone get away with being terrible
  - Fulfillment: Their own actions destroy them spectacularly
  - Example: "My coworker sabotaged everyone to get ahead. When she finally got promoted, the CEO reviewed her work. She was fired within a week for incompetence."

- **Rebirth:**
  - Pain: Betrayal leaves you broken, rock bottom
  - Fulfillment: Transform into stronger version, antagonist sees what they lost
  - Example: "My ex left me for my 'loser' life. The heartbreak made me focus. I built a company. Saw them at a restaurant I now own. They're still broke."

**Parameters:**
- `temperature: 0.8` (creative but grounded)
- `max_tokens: 1200` (room for 800+ word stories)

---

## Story Processing (Auto-Clean)

### Patterns to Remove/Replace
```python
# src/story_generator.py

PATTERNS_TO_REMOVE = [
    r"Let's call (him|her|them) \w+",
    r"We'll call (him|her|them) \w+",
    r"I'll call (him|her|them) \w+"
]

def clean_story(text: str) -> str:
    """Remove unwanted patterns from generated story."""
    for pattern in PATTERNS_TO_REMOVE:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE)

    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text).strip()

    return text
```

---

## Voice Selection Logic (MVP)

### Simple Rule-Based Analysis
```python
# src/voice_selector.py

def select_voice(story_text: str) -> str:
    """
    Auto-select voice based on story content.

    Returns voice profile key (e.g., 'american_male_young')
    """
    text_lower = story_text.lower()

    # Gender detection (pronouns)
    male_pronouns = text_lower.count(" he ") + text_lower.count(" him ")
    female_pronouns = text_lower.count(" she ") + text_lower.count(" her ")

    # Accent detection (location keywords)
    british_keywords = ["london", "britain", "england", "uk"]
    is_british = any(keyword in text_lower for keyword in british_keywords)

    # Decision logic
    if is_british:
        return "british_female_young"
    elif male_pronouns > female_pronouns:
        return "american_male_young"
    else:
        return "american_female_young"  # Default
```

**Future Enhancement (Phase 2):** Use LLM to analyze and suggest voices with reasoning.

---

## Voice Live Integration

### Simplified `narrator.py` (Copy from `application/comms/`)

```python
# src/narrator.py

import asyncio
from pathlib import Path
from application.comms.voice_live_client import VoiceLiveClient
from application.agent.config import Settings

class StoryNarrator:
    """Simplified Voice Live client for story narration."""

    def __init__(self, settings: Settings):
        self.client = VoiceLiveClient(settings)
        self.audio_chunks = []

    async def narrate_story(
        self,
        story_text: str,
        voice_id: str,
        output_file: Path
    ) -> None:
        """
        Generate audio narration for story.

        Args:
            story_text: Full story text
            voice_id: Voice Live voice ID (e.g., 'en-US-AvaMultilingualNeural')
            output_file: Path to save WAV file
        """
        # Register callback to collect audio chunks
        self.client.register_audio_callback(self._collect_audio)

        # Connect with unique session ID
        session_id = f"story_{output_file.stem}"
        await self.client.connect(session_id)

        # Send story text for TTS (with voice selection if API supports)
        # TODO: Verify Voice Live API supports voice_id parameter
        await self.client.send_text(story_text)

        # Wait for audio generation to complete
        await asyncio.sleep(5)  # Adjust based on story length

        # Save audio to file
        self._save_audio(output_file)

        # Cleanup
        await self.client.disconnect()

    async def _collect_audio(self, audio_bytes: bytes) -> None:
        """Callback to collect audio chunks."""
        self.audio_chunks.append(audio_bytes)

    def _save_audio(self, output_file: Path) -> None:
        """Save collected audio chunks to WAV file."""
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with output_file.open('wb') as f:
            for chunk in self.audio_chunks:
                f.write(chunk)

        # Clear chunks for next narration
        self.audio_chunks = []
```

**Note:** May need adjustments based on actual Voice Live API voice selection method.

---

## CLI Interface (main.py)

### Commands
```python
# main.py

import typer
from rich.console import Console

app = typer.Typer()
console = Console()

@app.command()
def add_prompt(
    text: str = typer.Option(None, "--text", "-t"),
    file: str = typer.Option(None, "--file", "-f"),
    source: str = typer.Option("Manual", "--source", "-s")
):
    """Add a new writing prompt."""
    # Implementation
    pass

@app.command()
def list_prompts(unused: bool = typer.Option(False, "--unused")):
    """List all prompts (optionally filter unused)."""
    # Implementation
    pass

@app.command()
def generate_story(
    prompt_id: str = typer.Option(None, "--prompt-id"),
    prompt_text: str = typer.Option(None, "--prompt")
):
    """Generate story from prompt."""
    # Implementation
    pass

@app.command()
def narrate(story_id: str):
    """Generate audio narration for story."""
    # Implementation
    pass

@app.command()
def generate_reel(
    prompt_id: str = typer.Option(None, "--prompt-id"),
    prompt_text: str = typer.Option(None, "--prompt")
):
    """Full pipeline: prompt → story → audio."""
    # Implementation
    pass

if __name__ == "__main__":
    app()
```

---

## Dependencies (pyproject.toml)

```toml
[project]
name = "story-narration-reels"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "langchain-openai>=0.1.0",
    "websockets>=12.0",
    "pydantic>=2.5.0",
    "pydantic-settings>=2.1.0",
    "typer>=0.9.0",
    "rich>=13.0.0",
    "structlog>=24.1.0",
    "pyyaml>=6.0",
    "azure-identity>=1.15.0",
    "azure-keyvault-secrets>=4.7.0"
]
```

**Install:**
```bash
cd story_narration_reels
uv venv
source .venv/bin/activate  # macOS/Linux
uv sync
```

---

## Prompt Sources (Manual for MVP)

### `sources/prompt_sources.md`
```markdown
# Story Prompt Sources

## Reddit (Weekly Top Posts)
1. **r/WritingPrompts** - https://reddit.com/r/WritingPrompts/top/?t=week
   - Best for: General fiction, creative scenarios
   - Frequency: Check Monday mornings for top weekly posts

2. **r/nosleep** - https://reddit.com/r/nosleep/top/?t=week
   - Best for: Horror, suspense, creepy stories
   - Note: Filter for prompts, not full stories

3. **r/HFY** (Humanity, Fuck Yeah) - https://reddit.com/r/HFY/top/?t=week
   - Best for: Sci-fi, humanity triumphs
   - Note: Look for prompt-style posts

## Twitter/X
- **#writingprompts** hashtag
- **@writing_prompts** account
- Search "writing prompt" filter:recent

## Writing Sites
- **Reedsy Prompts:** https://blog.reedsy.com/creative-writing-prompts/
  - Weekly contests with new prompts
- **Writers Digest:** https://www.writersdigest.com/prompts
  - Updated regularly

## Process
1. Visit sources weekly (Monday mornings)
2. Copy 5-10 top prompts
3. Paste into `main.py add-prompt` or batch file
4. Verify no duplicates before adding
```

---

## MVP Scope (What's EXCLUDED)

**Phase 2+ Features (Not MVP):**
- ❌ Interactive voice tweaking
- ❌ LLM-based voice analysis with confidence scores
- ❌ Reddit API auto-scraping (PRAW)
- ❌ Semantic de-duplication (embeddings)
- ❌ Batch processing
- ❌ Multiple voice styles per profile
- ❌ Auto-prompt generation via LLM
- ❌ MP3 export (WAV only for MVP)
- ❌ Web UI

**MVP Focus:**
- ✅ Manual prompt management
- ✅ LLM story generation (GPT-4o-mini)
- ✅ Simple rule-based voice selection
- ✅ Voice Live TTS audio generation
- ✅ CLI interface
- ✅ Basic de-duplication (prompt IDs)

---

## Implementation Checklist

### Week 1: Core Setup
- [ ] Create project structure
- [ ] Set up uv environment + dependencies
- [ ] Copy/adapt `voice_live_client.py` → `narrator.py`
- [ ] Copy/adapt `config.py` → `src/config.py`
- [ ] Create `voice_profiles.yaml`
- [ ] Create `prompt_sources.md`

### Week 2: Data & Generation
- [ ] Implement `prompt_manager.py` (add, list, load)
- [ ] Implement `story_generator.py` (LLM integration)
- [ ] Implement story cleaning (remove "let's call")
- [ ] Implement `voice_selector.py` (simple rules)
- [ ] Create JSON data files structure

### Week 3: Audio & CLI
- [ ] Complete `narrator.py` (Voice Live TTS)
- [ ] Test audio generation + file saving
- [ ] Build CLI (`main.py`) with all commands
- [ ] End-to-end test: prompt → story → audio

### Week 4: Testing & Docs
- [ ] Manual test with 10 prompts
- [ ] Validate audio quality + duration
- [ ] Write `README.md` usage guide
- [ ] Document any Voice Live API quirks
- [ ] Seed initial 40-50 prompts

---

## Success Criteria

**MVP is complete when:**
1. ✅ Can add 50 prompts manually via CLI
2. ✅ Generate 10 unique stories (600-800 words each)
3. ✅ Auto-select voice for each story (3 voice options)
4. ✅ Generate 10 audio files (3-4 min each, WAV format)
5. ✅ No duplicate prompts or stories
6. ✅ Audio quality acceptable for social media reels
7. ✅ Full pipeline runs without manual intervention

**Quality Checks:**
- Stories have no "let's call her X" phrases
- Stories use generic descriptors instead of names
- Audio is clear and properly paced
- Voice selection feels appropriate for story content

---

## Answered Questions ✅

1. **LLM Provider:** ✅ OpenAI (same as application/ directory uses)
2. **Prompt Library:** ✅ Will have mapped examples from various sources
3. **Source Tracking:** ✅ Maintain file with list of sources
4. **Storage:** ✅ JSON files for MVP
5. **Audio Format:** ✅ WAV only
6. **Prompt Seeding:** ✅ Initial 5-10 high-quality prompts from:
   - r/nosleep
   - r/shortscarystories
   - r/HFY
   - r/WritingPrompts
   - Twitter/X writing communities

## Open Questions / To Verify

1. **Voice Live API:** Does it support voice selection via API parameter, or is it set per endpoint?
2. **API Costs:** Estimate cost per 4-min audio generation (Voice Live pricing)
3. **Session Handling:** Voice Live session timeout for long stories?

---

## Next Steps

1. ✅ **Review & approve this MVP plan**
2. Create project structure + uv environment
3. Copy/adapt existing code from `application/`
4. Implement Phase 1 (data management + story generation)
5. Implement Phase 2 (audio generation)
6. Build CLI
7. Test with real prompts

---

**Status:** Ready for implementation approval

**Estimated Time:** 2-3 weeks for full MVP

**Dependencies:**
- OpenAI API key (already have)
- Voice Live API access (already configured in main app)
- Initial prompt library (user to provide or generate?)
