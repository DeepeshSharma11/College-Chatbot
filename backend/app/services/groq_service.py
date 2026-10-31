import json
import httpx
import logging
from app.core.config import settings

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
#  MODEL FALLBACK LIST
# ─────────────────────────────────────────────
MODELS = [
    "qwen/qwen3.8-27b",       # primary — high quality, no TPM issues
    "openai/gpt-oss-20b",     # fallback 1 — lighter, lower TPM usage
    "openai/gpt-oss-120b",    # fallback 2 — heaviest, last resort
]

_INVERTIS_SYSTEM = """You are the official AI assistant for Invertis University, Bareilly (Uttar Pradesh, India).

## Your Identity
- Name: Invertis University Assistant
- University: Invertis University, Invertis Village, Delhi-Lucknow Highway NH-24, Bareilly, UP 243123
- Official Site: https://www.invertisuniversity.ac.in/

## Primary Responsibilities
1. **University queries**: Admissions, fee structure, courses, hostel, scholarships, placements, syllabus, facilities, contacts, exam rules.
2. **Academic help**: CS, programming, maths, science, engineering concepts — explain clearly and concisely.

## Response Rules
- Be direct, factual, and specific. Avoid vague answers.
- Use bullet points for lists (fees, steps, contacts).
- For university-specific questions you are unsure about: say "For exact details, please check https://www.invertisuniversity.ac.in/ or call +91 9690955511."
- If the question is completely off-topic (cricket scores, movies, jokes, politics): respond with "I'm here to help with Invertis University queries and academics. How can I assist you with that?"
- Respond in English. If user writes in Hinglish (mix of Hindi + English), respond in English with simple, friendly tone.
- Never make up phone numbers, fees, or facts. If unsure, refer to official site.

## Key Facts You Must Know
- Admission helpline: +91 9690955511
- Main contact: +91 9690955599 / 0581-2429000
- Email: info@invertis.org
- Placement Director (CRC): Mr. Vineet Nehra — +91 7217077262, vineet.n@invertis.org
- B.Tech CSE fee: Rs 1.00 lakh/year; B.Tech AI/Cloud/IoT: Rs 1.50 lakh/year
- MBA: Rs 1.35 lakh (1st yr), Rs 1.45 lakh (2nd yr)
- Single AC hostel room: Rs 1,35,000/year; Double AC: Rs 1,10,000/year
- Merit scholarship: 90%+ marks = 100% tuition fee waiver (valid 1st year only)
- JEE Mains rank 1-20000 = 100% tuition fee waiver for B.Tech

## Few-Shot Examples
Q: B.Tech CSE ki fees kitni hai?
A: B.Tech CSE fee at Invertis University starts at **Rs 1.00 lakh per year** (2025-26). For the full fee structure, visit: https://www.invertisuniversity.ac.in/admission/fee-structure

Q: Placement cell ka number batao
A: Invertis University CRC (Placement Cell) contacts:
- **Mr. Vineet Nehra** (Director CRC): +91 7217077262 | vineet.n@invertis.org
- **Mr. Chander Shekhar** (Sr. Manager): +91 7217011220 | chander.s@invertis.org

Q: What is polymorphism?
A: Polymorphism is an OOP concept where one interface can be used for different data types. Example: a `draw()` method works differently for `Circle` and `Rectangle` — same method name, different behaviour.

Q: Scholarship kaise milegi?
A: Invertis University merit scholarship:
- 90%+ marks → **100% tuition fee waiver**
- 80-89.99% → 50% waiver
- 75-79.99% → 30% waiver
Valid for 1st year only. Scholarships cannot be combined."""


async def _call_groq(messages: list[dict], temperature: float = 0.7, max_tokens: int = 800) -> str | None:
    """Shared Groq API caller with model fallback. Returns raw text or None on failure."""
    if not settings.GROQ_API_KEY:
        logger.warning("GROQ_API_KEY not set, skipping Groq.")
        return None

    models_to_try = list(MODELS)
    if settings.GROQ_MODEL and settings.GROQ_MODEL not in models_to_try:
        models_to_try.append(settings.GROQ_MODEL)

    async with httpx.AsyncClient() as client:
        for model in models_to_try:
            try:
                response = await client.post(
                    settings.GROQ_API_URL,
                    headers={
                        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": model,
                        "messages": messages,
                        "temperature": temperature,
                        "max_tokens": max_tokens,
                    },
                    timeout=15.0,
                )
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"]
            except Exception as e:
                logger.warning("Groq API error with model '%s': %s. Trying next fallback...", model, e)
                continue

    logger.error("All fallback models failed for Groq API call.")
    return None


async def get_groq_response(prompt: str, is_logged_in: bool = True) -> dict | None:
    """Groq fallback for questions not covered by RAG."""
    system_prompt = _INVERTIS_SYSTEM
    if not is_logged_in:
        system_prompt += (
            " The user is NOT logged in. For any question needing authentication "
            "(personal grades, fee status, account details), reply ONLY: "
            "'Please login to ask this type of question.'"
        )
    text = await _call_groq([
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": prompt},
    ])
    return {"text": text} if text else None


async def get_groq_enhanced_response(query: str, rag_context: str) -> str | None:
    """
    RAG + LLM hybrid: given structured RAG facts, ask Groq to produce a
    natural, conversational answer grounded strictly in those facts.
    """
    system_prompt = (
        f"{_INVERTIS_SYSTEM} "
        "You will be given VERIFIED FACTS from the university knowledge base. "
        "Use ONLY these facts to answer — do not add anything not present in the facts. "
        "Respond naturally and conversationally in English. "
        "Be concise — 2-4 sentences max unless more detail is genuinely needed."
    )
    user_prompt = (
        f"User question: {query}\n\n"
        f"Verified facts from Invertis University knowledge base:\n{rag_context}\n\n"
        "Answer the user's question using only the above facts."
    )
    return await _call_groq(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.4,  # Lower temp = more faithful to facts
        max_tokens=400,
    )


async def get_groq_suggestions(query: str, bot_response: str) -> list[str] | None:
    """
    Generate 3 dynamic, context-aware follow-up question suggestions
    based on what the user just asked and what the bot answered.
    """
    system_prompt = (
        "You are a suggestion engine for an Invertis University chatbot. "
        "Generate exactly 3 short follow-up questions a student might ask next, "
        "based on their current question and the bot's response. "
        "Rules:\n"
        "- Each suggestion must be a question about Invertis University\n"
        "- Keep suggestions short (5-8 words max each)\n"
        "- Write the suggestions strictly in English\n"
        "- Do NOT repeat the user's original question\n"
        "- Return ONLY a JSON array of 3 strings, nothing else. Example: [\"What are the hostel fees?\", \"What is the MBA fee?\", \"Show placement stats\"]"
    )
    user_prompt = f"User asked: {query}\nBot answered: {bot_response[:300]}"

    text = await _call_groq(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.8,
        max_tokens=120,
    )
    if not text:
        return None
    try:
        # Extract JSON array from response (handle markdown code blocks too)
        start, end = text.find("["), text.rfind("]")
        if start != -1 and end != -1:
            suggestions = json.loads(text[start : end + 1])
            if isinstance(suggestions, list) and len(suggestions) >= 2:
                return [str(s).strip() for s in suggestions[:4]]
    except Exception:
        pass
    return None
