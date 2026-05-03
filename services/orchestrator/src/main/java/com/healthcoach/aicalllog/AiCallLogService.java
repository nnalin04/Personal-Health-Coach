package com.healthcoach.aicalllog;

import com.healthcoach.user.User;
import com.healthcoach.user.UserRepository;
import java.util.Optional;
import java.util.logging.Logger;
import org.springframework.stereotype.Service;

@Service
public class AiCallLogService {

    private static final Logger logger = Logger.getLogger(AiCallLogService.class.getName());

    private final AiCallLogRepository aiCallLogRepository;
    private final UserRepository userRepository;

    public AiCallLogService(AiCallLogRepository aiCallLogRepository, UserRepository userRepository) {
        this.aiCallLogRepository = aiCallLogRepository;
        this.userRepository = userRepository;
    }

    public void record(
            Long userId,
            String taskType,
            String endpoint,
            boolean success,
            boolean fallbackUsed,
            Integer statusCode,
            int latencyMs,
            String errorMessage
    ) {
        try {
            AiCallLog log = new AiCallLog();
            if (userId != null) {
                Optional<User> user = userRepository.findById(userId);
                user.ifPresent(log::setUser);
            }
            log.setTaskType(taskType);
            log.setEndpoint(endpoint);
            log.setSuccess(success);
            log.setFallbackUsed(fallbackUsed);
            log.setStatusCode(statusCode);
            log.setLatencyMs(Math.max(latencyMs, 0));
            log.setErrorMessage(errorMessage);
            aiCallLogRepository.save(log);
        } catch (Exception ex) {
            // Observability path must never break core user flows.
            logger.warning("Failed to persist ai_call_logs entry: " + ex.getMessage());
        }
    }
}
