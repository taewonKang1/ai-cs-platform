package com.aics.backend.global.ratelimit;

import java.time.Duration;

public record RateLimitResult(
        boolean allowed,
        long limit,
        long remaining,
        Duration retryAfter
) {
    public static RateLimitResult allowed(long limit, long remaining) {
        return new RateLimitResult(true, limit, remaining, Duration.ZERO);
    }

    public static RateLimitResult denied(long limit, long remaining, Duration retryAfter) {
        return new RateLimitResult(false, limit, remaining, retryAfter);
    }
}
