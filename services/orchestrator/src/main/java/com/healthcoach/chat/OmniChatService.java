package com.healthcoach.chat;

import com.healthcoach.aiclient.AiServiceClient;
import com.healthcoach.aiclient.dto.ParseProfileUpdateResponse;
import com.healthcoach.user.User;
import com.healthcoach.user.UserService;
import com.healthcoach.user.dto.UpdateProfileRequest;
import jakarta.validation.Validator;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.web.multipart.MultipartFile;

import java.time.Instant;
import java.util.Base64;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Orchestrates the OmniChat upload pipeline:
 *   FOOD   — validate image → base64 → insert task row → POST {ai}/tasks (202, async)
 *   REPORT — rejected (medical reports are phase 2)
 *   TEXT   — detect profile-update intent (sync) → apply or insert task row → POST {ai}/tasks
 * The AI engine writes the result into omni_chat_tasks; the app polls GET /api/v1/chat/tasks/{id}.
 *
 * Returns an {@link UploadResult} value type; {@link OmniChatController} translates it to HTTP.
 */
@Service
public class OmniChatService {

    private static final Logger log = LoggerFactory.getLogger(OmniChatService.class);

    private static final Set<String> ALLOWED_IMAGE_TYPES =
            Set.of("image/jpeg", "image/png", "image/webp", "image/heic");

    private final AiServiceClient aiServiceClient;
    private final UserService     userService;
    private final JdbcTemplate    jdbc;
    private final Validator       validator;

    public OmniChatService(
            AiServiceClient aiServiceClient,
            UserService     userService,
            JdbcTemplate    jdbc,
            Validator       validator
    ) {
        this.aiServiceClient = aiServiceClient;
        this.userService     = userService;
        this.jdbc            = jdbc;
        this.validator       = validator;
    }

    // ── Public API ────────────────────────────────────────────────────────────

    public UploadResult handleUpload(
            Long         userId,
            String       type,
            String       chatId,
            String       message,
            MultipartFile file
    ) {
        if ("REPORT".equalsIgnoreCase(type)) {
            return UploadResult.error("Medical reports are not available in this version");
        }
        UUID taskId = UUID.randomUUID();
        Map<String, String> userContext = buildUserContext(userId);

        return switch (type.toUpperCase()) {
            case "FOOD"   -> handleFood  (taskId, userId, chatId, file,    userContext);
            default       -> handleText  (taskId, userId, chatId, message, userContext);
        };
    }

    // ── Pipeline branches ─────────────────────────────────────────────────────

    private UploadResult handleFood(
            UUID taskId, Long userId, String chatId,
            MultipartFile file, Map<String, String> userContext
    ) {
        if (file != null && !file.isEmpty()) {
            String ct = file.getContentType();
            if (ct == null || !ALLOWED_IMAGE_TYPES.contains(ct)) {
                return UploadResult.error("Only JPEG, PNG, WEBP, and HEIC images are accepted");
            }
        }
        int estimatedSecs = 5;
        insertTask(taskId, userId, chatId, "FOOD", estimatedSecs);
        submit(taskId, Map.of(
            "taskType",    "FOOD",
            "taskId",      taskId.toString(),
            "userId",      userId.toString(),
            "chatId",      chatId,
            "imageUrl",    encodeFile(file),
            "userContext", userContext,
            "timestamp",   Instant.now().toEpochMilli()
        ));
        return UploadResult.accepted(taskId.toString(), estimatedSecs);
    }

    private UploadResult handleText(
            UUID taskId, Long userId, String chatId,
            String message, Map<String, String> userContext
    ) {
        if (message != null && !message.isBlank()) {
            ParseProfileUpdateResponse parsed = aiServiceClient.parseProfileUpdate(message);
            if (parsed.isProfileUpdate() && parsed.fields() != null) {
                if (applyProfileUpdate(userId, parsed.fields())) {
                    String confirmation = parsed.confirmationMessage() != null
                            ? parsed.confirmationMessage()
                            : "Got it! Your profile has been updated.";
                    return UploadResult.profileUpdated(taskId.toString(), confirmation);
                }
            }
        }
        int estimatedSecs = 3;
        insertTask(taskId, userId, chatId, "TEXT", estimatedSecs);
        submit(taskId, Map.of(
            "taskType",    "TEXT",
            "taskId",      taskId.toString(),
            "userId",      userId.toString(),
            "message",     message != null ? message : "",
            "userContext", userContext,
            "timestamp",   Instant.now().toEpochMilli()
        ));
        return UploadResult.accepted(taskId.toString(), estimatedSecs);
    }

    // ── Helpers ───────────────────────────────────────────────────────────────

    /**
     * Load user context for AI personalisation.
     * Prefers taste_profiles (richer) over the users table fallback.
     */
    Map<String, String> buildUserContext(Long userId) {
        try {
            var rows = jdbc.queryForList(
                "SELECT region, cuisine_style, dietary_restrictions, health_goal, " +
                "spice_preference, staple_grains FROM taste_profiles WHERE user_id = ?",
                userId
            );
            if (!rows.isEmpty()) {
                var tp = rows.get(0);
                return Map.of(
                    "region",              nullOr(str(tp, "region"),               "India"),
                    "cuisineStyle",        nullOr(str(tp, "cuisine_style"),        "mixed"),
                    "dietaryRestrictions", nullOr(str(tp, "dietary_restrictions"), "none"),
                    "healthGoal",          nullOr(str(tp, "health_goal"),          "general wellness"),
                    "spicePreference",     nullOr(str(tp, "spice_preference"),     "medium"),
                    "stapleGrains",        nullOr(str(tp, "staple_grains"),        "rice/wheat")
                );
            }
        } catch (Exception ignored) { /* taste_profiles not yet created — fall through */ }

        try {
            User user = userService.getById(userId);
            return Map.of(
                "region",              nullOr(user.getRegion(),              "India"),
                "cuisineStyle",        nullOr(user.getCuisineStyle(),        "mixed"),
                "dietaryRestrictions", nullOr(user.getDietaryRestrictions(), "none"),
                "healthGoal",          "general wellness",
                "spicePreference",     "medium",
                "stapleGrains",        "rice/wheat"
            );
        } catch (Exception e) {
            log.warn("Could not load user context for userId={}: {}", userId, e.getMessage());
            return Map.of(
                "region", "India", "cuisineStyle", "mixed", "dietaryRestrictions", "none",
                "healthGoal", "general wellness", "spicePreference", "medium", "stapleGrains", "rice/wheat"
            );
        }
    }

    /** Persist a new task record so the mobile app can poll for status. */
    private void insertTask(UUID taskId, Long userId, String chatId, String taskType, int estimatedSecs) {
        jdbc.update(
            "INSERT INTO omni_chat_tasks (id, user_id, chat_id, task_type, status, estimated_secs) VALUES (?, ?, ?, ?, 'PROCESSING', ?)",
            taskId, userId, chatId, taskType, (short) estimatedSecs
        );
    }

    /** Hand the task to the AI engine (202, async). On failure mark the row FAILED so the poller sees it. */
    private void submit(UUID taskId, Map<String, Object> payload) {
        try {
            aiServiceClient.submitTask(payload);
        } catch (Exception e) {
            log.warn("AI task submit failed taskId={}: {}", taskId, e.getMessage());
            jdbc.update(
                "UPDATE omni_chat_tasks SET status = 'FAILED', error_message = ?, completed_at = NOW() WHERE id = ?",
                "AI service unavailable, please try again", taskId
            );
        }
    }

    /** Apply parsed profile fields returned by the AI profile-update intent classifier. */
    private boolean applyProfileUpdate(Long userId, Map<String, Object> fields) {
        UpdateProfileRequest request = new UpdateProfileRequest(
            getInteger(fields, "age"),
            getString (fields, "gender"),
            getDouble (fields, "heightCm"),
            getString (fields, "healthGoal"),
            null, null,
            getString (fields, "region"),
            getString (fields, "cuisineStyle"),
            getString (fields, "dietaryRestrictions")
        );
        if (!validator.validate(request).isEmpty()) {
            log.warn("Ignoring invalid LLM profile update for userId={}", userId);
            return false;
        }
        userService.updateProfile(userId, request);
        return true;
    }

    /** Encode multipart file to base64 for for the AI engine request. */
    private static String encodeFile(MultipartFile file) {
        if (file == null || file.isEmpty()) return "";
        try {
            return Base64.getEncoder().encodeToString(file.getBytes());
        } catch (Exception e) {
            return "";
        }
    }

    private static String str(java.util.Map<String, Object> m, String k) {
        Object v = m.get(k); return v != null ? v.toString() : null;
    }

    private static String nullOr(String value, String fallback) {
        return (value != null && !value.isBlank()) ? value : fallback;
    }

    private String  getString (Map<String, Object> f, String k) { Object v = f.get(k); return v instanceof String  s ? s : null; }
    private Double  getDouble (Map<String, Object> f, String k) { Object v = f.get(k); return v instanceof Number  n ? n.doubleValue() : null; }
    private Integer getInteger(Map<String, Object> f, String k) { Object v = f.get(k); return v instanceof Number  n ? n.intValue()    : null; }
}
