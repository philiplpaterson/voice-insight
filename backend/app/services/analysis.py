import json
import logging
from dataclasses import dataclass

import litellm
from litellm import acompletion

from app.core.config import settings
from app.models import InsightType

logger = logging.getLogger(__name__)

# Configure LiteLLM
litellm.set_verbose = settings.DEBUG

ANALYSIS_SYSTEM_PROMPT = """You are an expert sales call analyst. Your task is to analyze sales call transcripts and extract actionable insights.

For each transcript, identify and extract:
1. OBJECTIONS: Customer concerns, hesitations, or pushback
2. QUESTIONS: Important questions asked by either party
3. COMMITMENTS: Promises, next steps, or agreements made
4. KEY_MOMENTS: Critical turning points or important statements
5. SENTIMENT: Overall emotional tone and changes throughout the call
6. SUMMARY: A concise summary of the call's main points and outcome

Respond with a JSON object containing arrays for each insight type. Each insight should have:
- "type": The insight type (objection, question, commitment, key_moment, sentiment, summary)
- "content": The actual insight text
- "confidence": A score from 0.0 to 1.0 indicating your confidence
- "context": Optional additional context or the original quote

Example response format:
{
  "insights": [
    {"type": "objection", "content": "Customer concerned about pricing being too high", "confidence": 0.9, "context": "That's more than we budgeted for this quarter"},
    {"type": "summary", "content": "Discovery call focused on understanding customer's current workflow...", "confidence": 0.95}
  ]
}"""


@dataclass
class ExtractedInsight:
    """A single insight extracted from analysis."""

    insight_type: InsightType
    content: str
    confidence: float
    extra_data: dict


@dataclass
class AnalysisResult:
    """Result from analysis service."""

    insights: list[ExtractedInsight]
    raw_response: str


class AnalysisService:
    """Service for analyzing transcripts using LiteLLM."""

    def __init__(self) -> None:
        pass

    async def analyze(self, transcript_text: str) -> AnalysisResult:
        """
        Analyze a transcript and extract insights.
        """
        if not transcript_text.strip():
            raise ValueError("Transcript text cannot be empty")

        logger.info(f"Starting analysis of transcript ({len(transcript_text)} chars)")

        response = await acompletion(
            model=settings.LLM_MODEL,
            messages=[
                {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": f"Analyze this sales call transcript and extract insights:\n\n{transcript_text}",
                },
            ],
            api_key=settings.OPENAI_API_KEY,
            response_format={"type": "json_object"},
            temperature=0.3,  # Lower temperature for more consistent analysis
        )

        raw_content = response.choices[0].message.content
        insights = self._parse_insights(raw_content)

        logger.info(f"Analysis complete: {len(insights)} insights extracted")

        return AnalysisResult(
            insights=insights,
            raw_response=raw_content,
        )

    def _parse_insights(self, raw_response: str) -> list[ExtractedInsight]:
        """Parse LLM response into ExtractedInsight objects."""
        insights = []

        try:
            data = json.loads(raw_response)
            raw_insights = data.get("insights", [])

            for raw in raw_insights:
                insight_type = self._map_insight_type(raw.get("type", ""))
                if insight_type is None:
                    continue

                insight = ExtractedInsight(
                    insight_type=insight_type,
                    content=raw.get("content", ""),
                    confidence=float(raw.get("confidence", 0.5)),
                    extra_data={
                        "context": raw.get("context"),
                    },
                )
                insights.append(insight)

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM response: {e}")
            # Return empty list if parsing fails
            return []

        return insights

    def _map_insight_type(self, type_str: str) -> InsightType | None:
        """Map string insight type to InsightType enum."""
        type_mapping = {
            "objection": InsightType.OBJECTION,
            "question": InsightType.QUESTION,
            "commitment": InsightType.COMMITMENT,
            "key_moment": InsightType.KEY_MOMENT,
            "sentiment": InsightType.SENTIMENT,
            "summary": InsightType.SUMMARY,
        }
        return type_mapping.get(type_str.lower())


analysis_service = AnalysisService()
