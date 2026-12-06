"""
Smart Router — dispatches a task (FOOD or TEXT) to its AI pipeline.

  FOOD → vision pipeline (nutrient_analysis_service.analyze_food)
  TEXT → plain LLM wellness answer

Called from services/task_runner.py. imageUrl is a base64 / data: value.
"""
import logging

from app.ai.base_client import WELLNESS_GUARDRAIL
from app.ai.model_router import get_client, get_vision_client

logger = logging.getLogger(__name__)

_TEXT_SYSTEM = (
    "You are a friendly fitness and nutrition coach for Indian users. Answer concisely (3-5 sentences), "
    "with regionally appropriate suggestions. If the question is unrelated to fitness, nutrition or "
    "wellness, politely redirect. " + WELLNESS_GUARDRAIL
)


def route_task(
    task_type: str,
    task_id: str,
    user_id: str,
    payload: dict,
    user_context: dict,
) -> dict:
    """Run a FOOD or TEXT task; returns the dict stored in omni_chat_tasks.result_json."""
    from app.services.nutrient_analysis_service import NutrientAnalysisService

    logger.info("Routing task %s type=%s user=%s", task_id, task_type, user_id)

    if task_type.upper() == "FOOD":
        service = NutrientAnalysisService()
        image_b64 = payload.get("imageUrl") or payload.get("image_base64")
        mime_type = payload.get("mime_type", "image/jpeg")
        if image_b64 and image_b64.startswith("data:"):  # data:<mime>;base64,<data>
            header, _, image_b64 = image_b64.partition(",")
            mime_type = header[5:].split(";")[0] or mime_type

        try:
            client = get_vision_client("FOOD")
        except Exception as exc:
            logger.warning("model_router.get_vision_client FOOD failed (%s) — using default", exc)
            client = None

        description = payload.get("description") or payload.get("chatId", "")
        result = service.analyze_food(
            image_base64=image_b64,
            description=description,
            image_mime_type=mime_type,
            user_context=user_context,
            client=client,
        )

        confidences = [f.confidence for f in (result.foods or []) if f.confidence is not None]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.5

        meal_log = {
            "dishName":   ", ".join(f.name for f in result.foods) if result.foods else (description or "Unknown food"),
            "calories":   result.total_calories,
            "proteinG":   result.protein_g,
            "carbsG":     result.carbs_g,
            "fatsG":      result.fats_g,
            "confidence": result.confidence_note,
        }

        if avg_confidence < 0.80:
            food_label = meal_log["dishName"] or "this food"
            return {
                "type":       "FOOD",
                "taskId":     task_id,
                "status":     "PARTIAL",
                "message":    (
                    f"I'm not fully confident about '{food_label}' "
                    f"(confidence: {avg_confidence:.0%}). "
                    "Could you add more detail — dish name, ingredients, or portion size? "
                    "I'll re-analyse once you confirm."
                ),
                "mealLog":    meal_log,
                "confidence": avg_confidence,
            }

        return {
            "type":    "FOOD",
            "taskId":  task_id,
            "status":  "COMPLETED",
            "mealLog": meal_log,
        }

    # TEXT
    query = payload.get("message", payload.get("text", ""))
    if not query:
        return {
            "type":    "TEXT",
            "taskId":  task_id,
            "status":  "COMPLETED",
            "message": "Please send a question and I'll do my best to help!",
        }

    try:
        text_client = get_client("TEXT")
        ctx = "; ".join(f"{k}={v}" for k, v in (user_context or {}).items())
        out = text_client.generate_json(
            _TEXT_SYSTEM,
            f"User profile: {ctx or 'n/a'}\nQuestion: {query}\n\nReturn JSON: {{\"answer\": \"...\"}}",
            temperature=0.5,
        )
        answer = str(out.get("answer", "")).strip()
    except Exception as exc:
        logger.error("TEXT answer failed for task %s: %s", task_id, exc)
        answer = ""
    return {
        "type":    "TEXT",
        "taskId":  task_id,
        "status":  "COMPLETED" if answer else "FAILED",
        "message": answer or "I'm having trouble answering right now. Please try again.",
    }
