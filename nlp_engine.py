import json
import re
from groq import Groq


def analyze_meeting_text(text, api_key):
    """
    Analyzes meeting text using the Groq API (Llama 3.3 70B) to extract
    structured insights. Returns a parsed dictionary on success.
    """
    if not api_key:
        return {"error": "API Key is missing. Please provide a valid Groq API Key in the sidebar."}

    try:
        client = Groq(api_key=api_key)

        system_prompt = (
            "You are an expert AI meeting assistant. "
            "You extract actionable, structured insights from meeting transcripts. "
            "You always respond ONLY with raw valid JSON — no markdown, no explanations, no code fences."
        )

        user_prompt = f"""Analyze the following meeting transcript and extract structured data.

MEETING TEXT:
{text}

---
Respond ONLY with a valid JSON object matching this exact structure (no markdown, no preamble):

{{
    "Summary": "Concise paragraph summarizing the meeting",
    "KeyPoints": ["Point 1", "Point 2", "Point 3"],
    "Decisions": ["Decision 1", "Decision 2"],
    "ActionItems": [
        {{
            "task": "Task description",
            "assigned_person": "Person name or 'Unassigned'",
            "deadline": "Date/Time mentioned or 'None'"
        }}
    ],
    "Insights": {{
        "sentiment": "Positive / Neutral / Negative",
        "keywords": ["word1", "word2", "word3"],
        "risks": ["Risk 1", "Risk 2"]
    }}
}}"""

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user",   "content": user_prompt}
            ],
            temperature=0.2,
            max_tokens=2048,
        )

        result_text = response.choices[0].message.content.strip()

        # Strip any accidental markdown code fences
        result_text = re.sub(r"^```json\s*", "", result_text)
        result_text = re.sub(r"^```\s*",     "", result_text)
        result_text = re.sub(r"\s*```$",     "", result_text)
        result_text = result_text.strip()

        try:
            return json.loads(result_text)
        except json.JSONDecodeError:
            print("Raw Groq response (failed JSON):\n", result_text)
            return {"error": "Failed to parse the AI response. The model did not return valid JSON."}

    except Exception as e:
        return {"error": f"An error occurred during AI analysis: {e}"}


# ──────────────────────────────────────────────────────────────
#  LOCAL FALLBACK  (no API key)
# ──────────────────────────────────────────────────────────────

def local_fallback_analysis(text):
    """
    Heuristic-based fallback when no API key is available.
    Extracts meaningful data using regex patterns and keyword detection.
    """
    sentences = [s.strip() for s in re.split(r'[.!?]', text) if len(s.strip()) > 10]

    # Build summary from first 3 sentences
    summary = " ".join(sentences[:3]).strip() + "." if sentences else "No summary available."

    key_points = []
    decisions  = []
    action_items = []
    risks = []

    decision_kws = ["decided", "agreed", "finalized", "confirmed", "approved", "resolved", "concluded"]
    action_kws   = ["will do", "assigned to", "will handle", "to do", "must", "action item",
                    "follow up", "complete by", "deadline", "responsible for", "take care"]
    risk_kws     = ["risk", "delay", "issue", "problem", "concern", "budget", "missing", "gap",
                    "blocked", "unclear", "uncertain"]
    pos_kws      = ["great", "good", "success", "perfect", "excellent", "agree", "confirmed",
                    "approved", "achieved", "on track"]
    neg_kws      = ["delay", "risk", "issue", "concern", "problem", "fail", "missing", "budget",
                    "blocked", "rejected", "overdue"]

    keywords_found = set()

    for sentence in sentences:
        lower = sentence.lower()

        # Collect keywords (words > 4 chars)
        for word in lower.split():
            cleaned = re.sub(r'[^a-z]', '', word)
            if len(cleaned) > 4:
                keywords_found.add(cleaned)

        if any(kw in lower for kw in decision_kws):
            decisions.append(sentence)
        elif any(kw in lower for kw in action_kws):
            action_items.append({
                "task":            sentence,
                "assigned_person": _extract_person(sentence),
                "deadline":        _extract_deadline(sentence)
            })
        elif any(kw in lower for kw in risk_kws):
            risks.append(sentence)
        elif len(key_points) < 5:
            key_points.append(sentence)

    # Sentiment scoring
    text_lower = text.lower()
    pos_score = sum(text_lower.count(w) for w in pos_kws)
    neg_score = sum(text_lower.count(w) for w in neg_kws)
    sentiment = "Positive" if pos_score > neg_score else ("Negative" if neg_score > pos_score else "Neutral")

    # Top 10 keywords by length (proxy for significance)
    top_keywords = sorted(keywords_found, key=len, reverse=True)[:10]

    # Defaults if nothing found
    if not decisions:    decisions.append("No clear decisions detected.")
    if not action_items: action_items.append({"task": "No clear action items found.", "assigned_person": "-", "deadline": "-"})
    if not key_points:   key_points.append("No distinct key points extracted.")
    if not risks:        risks.append("No specific risks identified.")

    return {
        "Summary":     summary,
        "KeyPoints":   key_points,
        "Decisions":   decisions,
        "ActionItems": action_items,
        "Insights": {
            "sentiment": sentiment,
            "keywords":  top_keywords,
            "risks":     risks
        }
    }


# ──────────────────────────────────────────────────────────────
#  HELPER UTILITIES
# ──────────────────────────────────────────────────────────────

def _extract_person(sentence):
    """Heuristic: find 'by/to/for <Name>' or the first capitalized word."""
    match = re.search(r'\b(?:by|assigned to|for|to)\s+([A-Z][a-z]+)', sentence)
    if match:
        return match.group(1)
    caps = re.findall(r'\b([A-Z][a-z]{2,})\b', sentence)
    exclude = {"The", "This", "That", "We", "Our", "All", "Any", "Its", "Also", "Then"}
    names = [c for c in caps if c not in exclude]
    return names[0] if names else "Unassigned"


def _extract_deadline(sentence):
    """Simple regex to find date/time references in a sentence."""
    patterns = [
        r'\b(?:by|before|until|on|due)\s+[\w\s,]+\d{4}',
        r'\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b',
        r'\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2}(?:st|nd|rd|th)?\b',
        r'\b(?:next week|this friday|eod|end of day|tomorrow|today|next month)\b',
        r'\b\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?\b',
    ]
    for pattern in patterns:
        match = re.search(pattern, sentence, re.IGNORECASE)
        if match:
            return match.group(0).strip()
    return "None"
