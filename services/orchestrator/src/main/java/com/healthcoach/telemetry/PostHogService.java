package com.healthcoach.telemetry;

import com.posthog.java.PostHog;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import jakarta.annotation.PostConstruct;
import jakarta.annotation.PreDestroy;
import java.util.Map;
import java.util.logging.Logger;

@Service
public class PostHogService {

    private static final Logger logger = Logger.getLogger(PostHogService.class.getName());

    @Value("${posthog.api.key:default_dummy_key}")
    private String apiKey;

    @Value("${posthog.host:https://app.posthog.com}")
    private String host;

    private PostHog posthog;

    @PostConstruct
    public void init() {
        if (!"default_dummy_key".equals(apiKey)) {
            posthog = new PostHog.Builder(apiKey).host(host).build();
            logger.info("PostHog initialized for telemetry.");
        } else {
            logger.warning("PostHog initialized without a valid API key; tracking is disabled/mocked.");
        }
    }

    public void capture(String distinctId, String eventName, Map<String, Object> properties) {
        if (posthog != null) {
            posthog.capture(distinctId, eventName, properties);
        } else {
            logger.info("PostHog capture (disabled): " + eventName + " for " + distinctId + " details: " + properties);
        }
    }

    @PreDestroy
    public void destroy() {
        if (posthog != null) {
            posthog.shutdown();
        }
    }
}
