import os
import json
import time
import asyncio
import logging
import hashlib
import math
from datetime import datetime
from typing import List, Optional, Dict, Any

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

from app.core.config import settings
from app.schemas.complaint import ExtractedComplaintMetadata
from app.exceptions.base import AIException

logger = logging.getLogger("nagardrishti")

DEPARTMENTS = {
    "water": ("Water Supply & Sewage", "Water Leakage", "Medium"),
    "pipe": ("Water Supply & Sewage", "Water Leakage", "Medium"),
    "sewage": ("Water Supply & Sewage", "Sewage Overflow", "High"),
    "pothole": ("Roads & Maintenance", "Pothole", "Low"),
    "road": ("Roads & Maintenance", "Road Damage", "Low"),
    "light": ("Electricity & Streetlights", "Streetlight Broken", "Low"),
    "garbage": ("Sanitation & Waste", "Garbage Dumping", "Low"),
}

VALID_PRIORITIES = {"High", "Medium", "Low"}

class GeminiService:
    def __init__(self):
        self.provider = settings.AI_PROVIDER.lower() if settings.AI_PROVIDER else "mock"
        self.gemini_client = None
        self.openai_client = None
        self.last_extraction_used_fallback = False
        self.last_embedding_used_fallback = False

        # Hosted clients are only selected when explicitly configured.
        if self.provider == "openai" and settings.OPENAI_API_KEY and OpenAI is not None:
            try:
                self.openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")

        # Try initializing Gemini if key is present
        if self.provider == "gemini" and settings.GEMINI_API_KEY and genai is not None:
            try:
                self.gemini_client = genai.Client(api_key=settings.GEMINI_API_KEY)
            except Exception as e:
                logger.error(f"Failed to initialize Gemini client: {e}")

        # Determine active status
        if self.provider == "openai" and self.openai_client:
            self.is_active = True
        elif self.provider == "gemini" and self.gemini_client:
            self.is_active = True
        else:
            self.is_active = False

    def load_prompt_template(self, prompt_version: str = settings.PROMPT_VERSION) -> str:
        """Load prompt template from file system under app/ai/prompts/."""
        prompt_path = os.path.join(
            os.path.dirname(__file__), "..", "ai", "prompts", f"extraction_{prompt_version}.txt"
        )
        try:
            with open(prompt_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.warning(f"Could not load prompt version '{prompt_version}' from file {prompt_path}: {e}. Using fallback inline template.")
            return "Extract issue_type, department, priority, location, summary as JSON from: \"{raw_text}\""

    async def extract_metadata(
        self,
        text: str,
        max_retries: int = 2,
        allow_mock_fallback: bool = True,
    ) -> ExtractedComplaintMetadata:
        """
        Extract metadata using OpenAI or Gemini with retry logic and graceful mock fallback.
        """
        self.last_extraction_used_fallback = False
        if not self.is_active:
            if not allow_mock_fallback:
                raise AIException("No active AI provider is configured.")
            return self._mock_extraction(text)

        prompt_template = self.load_prompt_template()
        prompt = prompt_template.format(raw_text=text)

        attempt = 0
        backoff_seconds = 1.0

        while attempt < max_retries:
            try:
                attempt += 1
                if self.provider == "openai" and self.openai_client:
                    logger.info(f"Invoking OpenAI extraction attempt {attempt}/{max_retries}...")
                    response = self.openai_client.chat.completions.create(
                        model=settings.OPENAI_GENERATION_MODEL,
                        messages=[
                            {
                                "role": "system",
                                "content": (
                                    "You are an AI assistant for municipal complaint classification. "
                                    "Output only valid JSON with fields: issue_type, department, priority (High, Medium, or Low), location, summary."
                                ),
                            },
                            {"role": "user", "content": prompt},
                        ],
                        response_format={"type": "json_object"},
                    )
                    raw_text = response.choices[0].message.content
                    data = json.loads(raw_text)
                elif self.provider == "gemini" and self.gemini_client:
                    logger.info(f"Invoking Gemini extraction attempt {attempt}/{max_retries}...")
                    response = self.gemini_client.models.generate_content(
                        model=settings.GEMINI_GENERATION_MODEL,
                        contents=prompt,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=ExtractedComplaintMetadata,
                        ),
                    )
                    data = json.loads(response.text)
                else:
                    return self._mock_extraction(text)

                # Validate Priority Enum
                if data.get("priority") not in VALID_PRIORITIES:
                    data["priority"] = "Medium"

                return ExtractedComplaintMetadata(**data)

            except Exception as e:
                logger.warning(f"{self.provider.upper()} API call failed on attempt {attempt}: {e}")
                if attempt >= max_retries:
                    if not allow_mock_fallback:
                        raise AIException(
                            f"{self.provider.upper()} extraction failed after {max_retries} attempts.",
                            detail=str(e),
                        ) from e
                    logger.error(f"Max retries exceeded for {self.provider} extraction. Invoking mock fallback.")
                    return self._mock_extraction(text)
                await asyncio.sleep(backoff_seconds)
                backoff_seconds *= 2.0

        if not allow_mock_fallback:
            raise AIException(f"{self.provider.upper()} extraction failed.")
        return self._mock_extraction(text)

    async def generate_embedding(self, text: str, max_retries: int = 2) -> Dict[str, Any]:
        """
        Generate 768-dim embedding vector along with model metadata.
        """
        self.last_embedding_used_fallback = False
        if not self.is_active:
            return self._mock_embedding(text)

        attempt = 0
        backoff_seconds = 1.0

        while attempt < max_retries:
            try:
                attempt += 1
                if self.provider == "openai" and self.openai_client:
                    response = self.openai_client.embeddings.create(
                        input=text,
                        model=settings.OPENAI_EMBEDDING_MODEL,
                        dimensions=768,
                    )
                    vector = response.data[0].embedding
                    return {
                        "vector": vector,
                        "embedding_model": settings.OPENAI_EMBEDDING_MODEL,
                        "embedding_version": settings.EMBEDDING_VERSION,
                        "embedding_created_at": datetime.utcnow().isoformat(),
                    }
                elif self.provider == "gemini" and self.gemini_client:
                    response = self.gemini_client.models.embed_content(
                        model=settings.EMBEDDING_MODEL,
                        contents=text,
                    )
                    vector = response.embeddings[0].values
                    return {
                        "vector": vector,
                        "embedding_model": settings.EMBEDDING_MODEL,
                        "embedding_version": settings.EMBEDDING_VERSION,
                        "embedding_created_at": datetime.utcnow().isoformat(),
                    }
                else:
                    return self._mock_embedding(text)
            except Exception as e:
                logger.warning(f"{self.provider.upper()} embedding generation attempt {attempt} failed: {e}")
                if attempt >= max_retries:
                    return self._mock_embedding(text)
                await asyncio.sleep(backoff_seconds)
                backoff_seconds *= 2.0

        return self._mock_embedding(text)

    def _mock_embedding(self, text: str) -> Dict[str, Any]:
        self.last_embedding_used_fallback = True
        vector = [0.0] * 768
        normalized_text = text.lower().strip()
        tokens = normalized_text.split()
        features = tokens + [f"{token[i:i + 3]}" for token in tokens for i in range(max(1, len(token) - 2))]
        for feature in features:
            digest = hashlib.sha256(feature.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % len(vector)
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign
        magnitude = math.sqrt(sum(value * value for value in vector))
        if magnitude:
            vector = [value / magnitude for value in vector]
        return {
            "vector": vector,
            "embedding_model": "local-hash-embedding",
            "embedding_version": settings.EMBEDDING_VERSION,
            "embedding_created_at": datetime.utcnow().isoformat(),
        }

    def _mock_extraction(self, text: str) -> ExtractedComplaintMetadata:
        self.last_extraction_used_fallback = True
        lower_text = text.lower()
        dept = "General Department"
        issue = "General Inquiry"
        priority = "Medium"
        location = "City Center"

        for key, val in DEPARTMENTS.items():
            if key in lower_text:
                dept, issue, priority = val
                break

        words = lower_text.split()
        for i, word in enumerate(words):
            if word in ["at", "near", "in"] and i + 1 < len(words):
                location = " ".join(words[i + 1 : i + 4]).title()
                break

        summary = text[:60] + "..." if len(text) > 60 else text
        return ExtractedComplaintMetadata(
            issue_type=issue,
            department=dept,
            priority=priority,
            location=location,
            summary=summary,
        )

gemini_service = GeminiService()
