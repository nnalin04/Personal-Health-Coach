package com.healthcoach.aiclient;

import com.healthcoach.telemetry.PostHogService;
import com.healthcoach.security.UserPrincipal;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import com.healthcoach.aiclient.dto.AiHealthResponse;
import com.healthcoach.aiclient.dto.AnalyzeHealthRequest;
import com.healthcoach.aiclient.dto.ExtractMetricsRequest;
import com.healthcoach.aiclient.dto.ExtractMetricsResponse;
import com.healthcoach.aiclient.dto.NutrientAnalyzeRequest;
import com.healthcoach.aiclient.dto.NutrientAnalyzeResponse;
import com.healthcoach.aiclient.dto.NutrientRecommendationRequest;
import com.healthcoach.aiclient.dto.NutrientRecommendationResponse;
import com.healthcoach.aiclient.dto.ParseMedicalReportRequest;
import com.healthcoach.aiclient.dto.ParseMedicalReportResponse;
import com.healthcoach.aiclient.dto.ParseProfileUpdateRequest;
import com.healthcoach.aiclient.dto.ParseProfileUpdateResponse;
import com.healthcoach.aiclient.dto.ParsedLabValues;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.logging.Logger;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.client.RestTemplate;

@Service
public class AiServiceClient {

    private static final Logger logger = Logger.getLogger(AiServiceClient.class.getName());

    private final RestTemplate restTemplate;
    private final String aiBaseUrl;
    private final PostHogService postHogService;

    public AiServiceClient(
            RestTemplate restTemplate,
            @Value("${app.ai.base-url}") String aiBaseUrl,
            PostHogService postHogService) {
        this.restTemplate = restTemplate;
        this.aiBaseUrl = aiBaseUrl;
        this.postHogService = postHogService;
    }

    public AiHealthResponse analyzeHealth(Map<String, Object> summary) {
        final long startedAtNs = System.nanoTime();
        final String endpoint = "/analyze-health";
        final String taskType = "ANALYZE_HEALTH";
        try {
            AnalyzeHealthRequest request = new AnalyzeHealthRequest(summary);
            AiHealthResponse response = restTemplate.postForObject(
                    aiBaseUrl + endpoint,
                    request,
                    AiHealthResponse.class
            );
            if (response == null) {
                logAiError(taskType, endpoint, null, "AI response was null");
                return defaultInsights();
            }
            return response;
        } catch (RestClientException ex) {
            logAiError(taskType, endpoint, extractStatusCode(ex), ex.getMessage());
            return defaultInsights();
        }
    }

    public ExtractMetricsResponse extractMetrics(String text) {
        final long startedAtNs = System.nanoTime();
        final String endpoint = "/extract-metrics";
        final String taskType = "EXTRACT_METRICS";
        try {
            ExtractMetricsRequest request = new ExtractMetricsRequest(text);
            ExtractMetricsResponse response = restTemplate.postForObject(
                    aiBaseUrl + endpoint,
                    request,
                    ExtractMetricsResponse.class
            );
            if (response == null) {
                logAiError(taskType, endpoint, null, "AI response was null");
                return new ExtractMetricsResponse(Collections.emptyList(), text);
            }
            return response;
        } catch (RestClientException ex) {
            logAiError(taskType, endpoint, extractStatusCode(ex), ex.getMessage());
            return new ExtractMetricsResponse(Collections.emptyList(), text);
        }
    }

    public ParseMedicalReportResponse parseMedicalReport(String fileName, String fileBase64, String extractedText) {
        final long startedAtNs = System.nanoTime();
        final String endpoint = "/parse-medical-report";
        final String taskType = "PARSE_MEDICAL_REPORT";
        try {
            ParseMedicalReportRequest request = new ParseMedicalReportRequest(fileName, fileBase64, extractedText);
            ParseMedicalReportResponse response = restTemplate.postForObject(
                    aiBaseUrl + endpoint,
                    request,
                    ParseMedicalReportResponse.class
            );
            if (response == null) {
                logAiError(taskType, endpoint, null, "AI response was null");
                return new ParseMedicalReportResponse(emptyParsedLabValues(),
                        List.of("No parsed output from AI parser"));
            }
            return response;
        } catch (RestClientException ex) {
            logAiError(taskType, endpoint, extractStatusCode(ex), ex.getMessage());
            return new ParseMedicalReportResponse(emptyParsedLabValues(),
                    List.of("AI parser unavailable; report stored without extracted labs"));
        }
    }

    public NutrientAnalyzeResponse analyzeNutrients(String foodDescription, String region, String cuisineStyle, String dietary) {
        final long startedAtNs = System.nanoTime();
        final String endpoint = "/food/analyze-nutrients";
        final String taskType = "ANALYZE_NUTRIENTS";
        try {
            NutrientAnalyzeRequest request = new NutrientAnalyzeRequest(foodDescription, region, cuisineStyle, dietary);
            NutrientAnalyzeResponse response = restTemplate.postForObject(
                aiBaseUrl + endpoint,
                request,
                NutrientAnalyzeResponse.class
            );
            if (response == null) {
                logAiError(taskType, endpoint, null, "AI response was null");
                return emptyNutrientResponse();
            }
            return response;
        } catch (RestClientException ex) {
            logAiError(taskType, endpoint, extractStatusCode(ex), ex.getMessage());
            return emptyNutrientResponse();
        }
    }

    public NutrientRecommendationResponse getNutrientRecommendations(
            List<Map<String, Object>> deficiencyProfile,
            String foodHistorySummary,
            Map<String, Object> userContext) {
        final long startedAtNs = System.nanoTime();
        final String endpoint = "/nutrient/recommendations";
        final String taskType = "NUTRIENT_RECOMMENDATIONS";
        try {
            NutrientRecommendationRequest request = new NutrientRecommendationRequest(deficiencyProfile, foodHistorySummary, userContext);
            NutrientRecommendationResponse response = restTemplate.postForObject(
                aiBaseUrl + endpoint,
                request,
                NutrientRecommendationResponse.class
            );
            if (response == null) {
                logAiError(taskType, endpoint, null, "AI response was null");
                return emptyRecommendationResponse();
            }
            return response;
        } catch (RestClientException ex) {
            logAiError(taskType, endpoint, extractStatusCode(ex), ex.getMessage());
            return emptyRecommendationResponse();
        }
    }

    /**
     * Call AI engine to classify and parse a natural-language profile update.
     * Returns a non-null response; isProfileUpdate=false on any failure.
     */
    public ParseProfileUpdateResponse parseProfileUpdate(String message) {
        final long startedAtNs = System.nanoTime();
        final String endpoint = "/api/v1/chat/parse-profile-update";
        final String taskType = "PARSE_PROFILE_UPDATE";
        try {
            ParseProfileUpdateRequest request = new ParseProfileUpdateRequest(message);
            ParseProfileUpdateResponse response = restTemplate.postForObject(
                    aiBaseUrl + endpoint,
                    request,
                    ParseProfileUpdateResponse.class
            );
            if (response == null) {
                logAiError(taskType, endpoint, null, "AI response was null");
                return new ParseProfileUpdateResponse(false, null, null);
            }
            return response;
        } catch (RestClientException ex) {
            logger.warning("Profile update parsing unavailable: " + ex.getMessage());
            logAiError(taskType, endpoint, extractStatusCode(ex), ex.getMessage());
            return new ParseProfileUpdateResponse(false, null, null);
        }
    }

    private Integer extractStatusCode(RestClientException ex) {
        if (ex instanceof RestClientResponseException responseException) {
            return responseException.getRawStatusCode();
        }
        return null;
    }

    private void logAiError(String taskType, String endpoint, Integer statusCode, String errorMessage) {
        String userId = "anonymous";
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        if (auth != null && auth.getPrincipal() instanceof UserPrincipal principal) {
            userId = String.valueOf(principal.getId());
        }
        
        Map<String, Object> props = Map.of(
            "task_type", taskType,
            "endpoint", endpoint,
            "status_code", statusCode != null ? statusCode : -1,
            "error_message", errorMessage != null ? errorMessage : "Unknown error"
        );
        postHogService.capture(userId, "ai_call_failed", props);
    }

    private NutrientAnalyzeResponse emptyNutrientResponse() {
        return new NutrientAnalyzeResponse(Collections.emptyList(), Collections.emptyMap(),
                null, null, null, null, "AI analysis unavailable");
    }

    private NutrientRecommendationResponse emptyRecommendationResponse() {
        return new NutrientRecommendationResponse(Collections.emptyList(), Collections.emptyList(), Collections.emptyList());
    }

    private AiHealthResponse defaultInsights() {
        return new AiHealthResponse(
                List.of("Increase whole-food protein intake spread across meals."),
                List.of("Prioritize 3-4 resistance sessions per week with progressive overload."),
                List.of("Maintain 7-9 hours of sleep and one lighter training day weekly."),
                List.of("Track trends and discuss persistent abnormalities with your clinician."),
                "This is educational guidance only and not a diagnosis."
        );
    }

    private ParsedLabValues emptyParsedLabValues() {
        return new ParsedLabValues(
                null, null, null, null, null, null, null, null,
                null, null, null, null
        );
    }
}
