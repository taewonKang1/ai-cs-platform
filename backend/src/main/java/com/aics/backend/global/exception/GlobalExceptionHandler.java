package com.aics.backend.global.exception;

import com.aics.backend.global.ratelimit.RateLimitExceededException;
import com.aics.backend.global.ratelimit.RateLimitResult;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

@RestControllerAdvice
public class GlobalExceptionHandler {

    @ExceptionHandler(RateLimitExceededException.class)
    public ResponseEntity<ErrorResponse> handleRateLimitExceeded(RateLimitExceededException e) {
        RateLimitResult result = e.getResult();
        HttpHeaders headers = new HttpHeaders();
        headers.add(HttpHeaders.RETRY_AFTER, String.valueOf(Math.max(1, result.retryAfter().toSeconds())));
        headers.add("X-RateLimit-Limit", String.valueOf(result.limit()));
        headers.add("X-RateLimit-Remaining", String.valueOf(result.remaining()));

        ErrorResponse error = new ErrorResponse("RATE_LIMIT_EXCEEDED", e.getMessage());
        return ResponseEntity.status(HttpStatus.TOO_MANY_REQUESTS).headers(headers).body(error);
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ErrorResponse> handleException(Exception e) {
        ErrorResponse error = new ErrorResponse("INTERNAL_ERROR", e.getMessage());
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).body(error);
    }

    public record ErrorResponse(String code, String message) {
    }
}
