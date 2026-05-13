package com.aics.backend.global.ratelimit;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.data.redis.core.script.DefaultRedisScript;
import org.springframework.stereotype.Service;

import java.time.Duration;
import java.util.List;

@Service
public class RateLimitService {

    private static final Logger log = LoggerFactory.getLogger(RateLimitService.class);

    private static final String TOKEN_BUCKET_SCRIPT = """
            local key = KEYS[1]
            local capacity = tonumber(ARGV[1])
            local refill_tokens = tonumber(ARGV[2])
            local refill_interval_ms = tonumber(ARGV[3])
            local now = tonumber(ARGV[4])
            local ttl_ms = tonumber(ARGV[5])

            local bucket = redis.call('HMGET', key, 'tokens', 'last_refill')
            local tokens = tonumber(bucket[1])
            local last_refill = tonumber(bucket[2])

            if tokens == nil then
              tokens = capacity
              last_refill = now
            end

            local elapsed = math.max(0, now - last_refill)
            local refills = math.floor(elapsed / refill_interval_ms)
            if refills > 0 then
              tokens = math.min(capacity, tokens + (refills * refill_tokens))
              last_refill = last_refill + (refills * refill_interval_ms)
            end

            local allowed = 0
            local retry_after_ms = 0
            if tokens >= 1 then
              tokens = tokens - 1
              allowed = 1
            else
              retry_after_ms = math.max(1, refill_interval_ms - (now - last_refill))
            end

            redis.call('HMSET', key, 'tokens', tokens, 'last_refill', last_refill)
            redis.call('PEXPIRE', key, ttl_ms)

            return {allowed, tokens, retry_after_ms}
            """;

    private final StringRedisTemplate redisTemplate;
    private final DefaultRedisScript<List> tokenBucketScript;
    private final long messageIngestCapacity;
    private final long messageIngestRefillTokens;
    private final long messageIngestRefillIntervalMillis;

    public RateLimitService(
            StringRedisTemplate redisTemplate,
            @Value("${aics.rate-limit.message-ingest.capacity:60}") long messageIngestCapacity,
            @Value("${aics.rate-limit.message-ingest.refill-tokens:1}") long messageIngestRefillTokens,
            @Value("${aics.rate-limit.message-ingest.refill-interval-seconds:1}") long messageIngestRefillIntervalSeconds
    ) {
        this.redisTemplate = redisTemplate;
        this.messageIngestCapacity = messageIngestCapacity;
        this.messageIngestRefillTokens = messageIngestRefillTokens;
        this.messageIngestRefillIntervalMillis = Duration.ofSeconds(messageIngestRefillIntervalSeconds).toMillis();
        this.tokenBucketScript = new DefaultRedisScript<>(TOKEN_BUCKET_SCRIPT, List.class);
    }

    public RateLimitResult consumeMessageIngest(String subject) {
        String key = "rate:message-ingest:" + subject;
        return consumeTokenBucket(
                key,
                messageIngestCapacity,
                messageIngestRefillTokens,
                messageIngestRefillIntervalMillis
        );
    }

    private RateLimitResult consumeTokenBucket(String key, long capacity, long refillTokens, long refillIntervalMillis) {
        if (refillIntervalMillis <= 0 || capacity <= 0 || refillTokens <= 0) {
            return RateLimitResult.allowed(capacity, capacity);
        }

        long now = System.currentTimeMillis();
        long ttlMillis = Math.max(refillIntervalMillis * 2, refillIntervalMillis * capacity / refillTokens * 2);

        try {
            List<?> result = redisTemplate.execute(
                    tokenBucketScript,
                    List.of(key),
                    Long.toString(capacity),
                    Long.toString(refillTokens),
                    Long.toString(refillIntervalMillis),
                    Long.toString(now),
                    Long.toString(ttlMillis)
            );
            if (result == null || result.size() < 3) {
                return RateLimitResult.allowed(capacity, capacity);
            }

            long allowed = toLong(result.get(0));
            long remaining = toLong(result.get(1));
            long retryAfterMillis = toLong(result.get(2));

            if (allowed == 1) {
                return RateLimitResult.allowed(capacity, remaining);
            }
            return RateLimitResult.denied(capacity, remaining, Duration.ofMillis(retryAfterMillis));
        } catch (RuntimeException e) {
            log.warn("Redis rate limit check failed; allowing request. key={}", key, e);
            return RateLimitResult.allowed(capacity, capacity);
        }
    }

    private long toLong(Object value) {
        if (value instanceof Number number) {
            return number.longValue();
        }
        return Long.parseLong(String.valueOf(value));
    }
}
