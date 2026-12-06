package com.healthcoach.chat;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.contains;
import static org.mockito.Mockito.doThrow;
import static org.mockito.Mockito.inOrder;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.healthcoach.aiclient.AiServiceClient;
import com.healthcoach.aiclient.dto.ParseProfileUpdateResponse;
import com.healthcoach.user.UserService;
import jakarta.validation.Validator;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.InOrder;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.client.RestClientException;

class OmniChatServiceTest {

    private AiServiceClient ai;
    private JdbcTemplate jdbc;
    private OmniChatService service;

    @BeforeEach
    void setUp() {
        ai = mock(AiServiceClient.class);
        jdbc = mock(JdbcTemplate.class);
        when(ai.parseProfileUpdate(anyString())).thenReturn(new ParseProfileUpdateResponse(false, null, null));
        service = new OmniChatService(ai, mock(UserService.class), jdbc, mock(Validator.class));
    }

    @Test
    void text_savesTaskBeforeCallingAi() {
        UploadResult r = service.handleUpload(1L, "TEXT", "c1", "hello", null);

        assertEquals(UploadResult.Kind.ACCEPTED, r.kind());
        InOrder order = inOrder(jdbc, ai);
        order.verify(jdbc).update(contains("INSERT INTO omni_chat_tasks"), any(Object[].class));
        order.verify(ai).submitTask(any());
    }

    @Test
    void aiFailure_marksTaskFailed_andDoesNotThrow() {
        doThrow(new RestClientException("down")).when(ai).submitTask(any());

        UploadResult r = service.handleUpload(1L, "TEXT", "c1", "hello", null);

        assertEquals(UploadResult.Kind.ACCEPTED, r.kind());
        verify(jdbc).update(contains("SET status = 'FAILED'"), any(Object[].class));
    }

    @Test
    void report_isRejected() {
        UploadResult r = service.handleUpload(1L, "REPORT", "c1", null, null);

        assertEquals(UploadResult.Kind.ERROR, r.kind());
        assertEquals("Medical reports are not available in this version", r.message());
        verify(ai, never()).submitTask(any());
    }
}
