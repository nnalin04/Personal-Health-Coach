import time
import posthog
import sentry_sdk
from contextvars import ContextVar
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from app.utils.db import get_db_conn
import logging

logger = logging.getLogger(__name__)

# ContextVar used to store custom metrics set by the route logic
telemetry_data: ContextVar[dict] = ContextVar("telemetry_data", default={})

def set_telemetry(**kwargs):
    """Call this inside a route/service to append detailed telemetry for the request."""
    current = telemetry_data.get().copy()
    current.update(kwargs)
    telemetry_data.set(current)

class AITelemetryMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        telemetry_data.set({})
        start_time = time.monotonic()
        
        # Inject standard telemetry info
        task_type = request.url.path.strip("/").upper().replace("-", "_").replace("/", "_")
        endpoint = request.url.path
        user_id_header = request.headers.get("X-User-Id")
        user_id = int(user_id_header) if user_id_header and user_id_header.isdigit() else None
        
        success = True
        status_code = None
        error_message = None
        
        try:
            response = await call_next(request)
            status_code = response.status_code
            if status_code >= 400:
                success = False
                error_message = f"HTTP {status_code}"
            return response
        except Exception as e:
            success = False
            status_code = 500
            error_message = str(e)
            
            # Fire posthog error tracking if natively crashing
            import os
            distinct_id = str(user_id) if user_id else "anonymous"
            posthog.capture(distinct_id, "ai_engine_crash", {"error": error_message, "endpoint": endpoint})
            sentry_sdk.capture_exception(e)
            
            raise e
        finally:
            latency_ms = int((time.monotonic() - start_time) * 1000)
            
            # Extract data set by the endpoint
            t_data = telemetry_data.get()
            
            # Write to db (blocking execute inside finally block for async context)
            if endpoint in {"/analyze-health", "/parse-medical-report", "/extract-metrics", "/food/analyze-nutrients", "/nutrient/recommendations", "/api/v1/chat/parse-profile-update"}:
                conn = None
                try:
                    conn = get_db_conn()
                    with conn.cursor() as cur:
                        cur.execute("""
                            INSERT INTO ai_call_logs (
                                user_id, task_type, endpoint, success, fallback_used, status_code, latency_ms,
                                error_message, input_tokens, output_tokens, provider, model_name, estimated_cost
                            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """, (
                            user_id,
                            t_data.get("task_type", task_type),
                            endpoint,
                            success,
                            t_data.get("fallback_used", False),
                            status_code,
                            latency_ms,
                            error_message or t_data.get("error_message"),
                            t_data.get("input_tokens"),
                            t_data.get("output_tokens"),
                            t_data.get("provider", "UNKNOWN"),
                            t_data.get("model_name"),
                            t_data.get("estimated_cost")
                        ))
                    conn.commit()
                except Exception as dbe:
                    logger.error("Failed to write ai_telemetry to db: %s", dbe)
                finally:
                    if conn is not None:
                        conn.close()
