package com.healthcoach.aiclient.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

import java.util.List;
import java.util.Map;

// AI engine schema uses snake_case (app/schemas/nutrient.py NutrientRecommendationRequest).
public record NutrientRecommendationRequest(
    @JsonProperty("deficiency_profile") List<Map<String, Object>> deficiencyProfile,
    @JsonProperty("food_history_summary") String foodHistorySummary,
    @JsonProperty("user_context") Map<String, Object> userContext
) {}
