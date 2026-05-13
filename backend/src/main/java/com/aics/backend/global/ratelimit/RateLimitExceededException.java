package com.aics.backend.global.ratelimit;

public class RateLimitExceededException extends RuntimeException {

    private final RateLimitResult result;

    public RateLimitExceededException(String message, RateLimitResult result) {
        super(message);
        this.result = result;
    }

    public RateLimitResult getResult() {
        return result;
    }
}
