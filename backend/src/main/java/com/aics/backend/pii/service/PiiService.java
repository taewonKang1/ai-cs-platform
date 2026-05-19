package com.aics.backend.pii.service;

import com.aics.backend.pii.client.PiiMaskingClient;
import com.aics.backend.pii.dto.PiiCustomPatternDto;
import com.aics.backend.pii.dto.PiiEntityDto;
import com.aics.backend.pii.dto.PiiMaskingRequest;
import com.aics.backend.pii.dto.PiiMaskingResponse;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

@Service
public class PiiService {

    private static final List<Pattern> KOREAN_NAME_CONTEXT_PATTERNS = List.of(
            Pattern.compile("(?<![가-힣])([가-힣]{1,3}[가-힣&&[^님]])(?:님)?\\s*(?=(?:이름|성함|명의|주문자|수령인|받는\\s*분|받는사람|예금주))"),
            Pattern.compile("(?:이름|성함|명의|주문자|수령인|받는\\s*분|받는사람|예금주)\\s*(?:은|는|이|가|으로|로|:)?\\s*([가-힣]{1,3}[가-힣&&[^님]])(?:님)?(?=\\s|입니다|이에요|예요|이고|으로|로|$|[.!?,。！])"),
            Pattern.compile("(?:저는|제가|나는|본인은)\\s+([가-힣]{1,3}[가-힣&&[^님]])(?:입니다|이에요|예요|라고|이고|이고요)")
    );
    private static final Pattern NAME_MASK_PATTERN = Pattern.compile("\\[NAME_(\\d+)]");
    private static final List<String> KOREAN_NAME_BLOCKLIST = List.of(
            "고객", "주문", "배송", "환불", "교환", "상품", "문의", "상담", "사장", "이름", "성함", "명의", "주문자", "수령인", "예금주",
            "으로", "로"
    );

    private final PiiMaskingClient piiMaskingClient;

    public PiiService(PiiMaskingClient piiMaskingClient) {
        this.piiMaskingClient = piiMaskingClient;
    }

    public PiiMaskingResponse maskText(String traceId, UUID tenantId, String text) {
        return maskText(traceId, tenantId, text, List.of(), Map.of());
    }

    public PiiMaskingResponse maskText(String traceId, UUID tenantId, String text,
                                       List<PiiCustomPatternDto> customPatterns,
                                       Map<String, Object> options) {
        PiiMaskingRequest request = new PiiMaskingRequest(traceId, tenantId.toString(), text, "ko", customPatterns, options);
        PiiMaskingResponse response = piiMaskingClient.mask(request);
        if (response == null) {
            throw new PiiMaskingException("PII service returned an empty response");
        }
        return supplementKoreanNameMasking(response, text, options);
    }

    private PiiMaskingResponse supplementKoreanNameMasking(PiiMaskingResponse response, String fallbackText, Map<String, Object> options) {
        if (!isNameMaskingEnabled(options)) {
            return response;
        }

        String maskedText = response.maskedText();
        if (maskedText == null || maskedText.isBlank()) {
            maskedText = fallbackText == null ? "" : fallbackText;
        }
        if (maskedText.isBlank()) {
            return response;
        }

        List<NameMatch> matches = findKoreanNameMatches(maskedText);
        if (matches.isEmpty()) {
            return response;
        }

        int nextIndex = nextNameIndex(response.entities(), maskedText);
        StringBuilder supplemented = new StringBuilder(maskedText);
        List<PiiEntityDto> supplementalEntities = new ArrayList<>();

        for (int index = matches.size() - 1; index >= 0; index -= 1) {
            NameMatch match = matches.get(index);
            String mask = "[NAME_" + (nextIndex + index) + "]";
            supplemented.replace(match.start(), match.end(), mask);
            supplementalEntities.add(new PiiEntityDto(
                    "NAME",
                    match.value(),
                    mask,
                    match.start(),
                    match.end(),
                    0.88,
                    "backend-korean-name-context",
                    "backend_supplemental",
                    "contextual_korean_name"
            ));
        }
        supplementalEntities.sort(Comparator.comparing(PiiEntityDto::start));

        List<PiiEntityDto> entities = new ArrayList<>(response.entities());
        entities.addAll(supplementalEntities);

        return new PiiMaskingResponse(
                response.traceId(),
                supplemented.toString(),
                true,
                response.riskLevel(),
                entities,
                response.failedClosed(),
                response.residualEntities()
        );
    }

    private List<NameMatch> findKoreanNameMatches(String text) {
        List<NameMatch> matches = new ArrayList<>();
        for (Pattern pattern : KOREAN_NAME_CONTEXT_PATTERNS) {
            Matcher matcher = pattern.matcher(text);
            while (matcher.find()) {
                String value = matcher.group(1);
                int start = matcher.start(1);
                int end = matcher.end(1);
                if (isPlausibleKoreanName(value) && matches.stream().noneMatch(match -> match.overlaps(start, end))) {
                    matches.add(new NameMatch(start, end, value));
                }
            }
        }
        matches.sort(Comparator.comparing(NameMatch::start));
        return matches;
    }

    private boolean isPlausibleKoreanName(String value) {
        return value != null
                && value.length() >= 2
                && value.length() <= 4
                && value.matches("[가-힣]+")
                && !KOREAN_NAME_BLOCKLIST.contains(value);
    }

    private boolean isNameMaskingEnabled(Map<String, Object> options) {
        if (options == null) {
            return true;
        }
        Object snakeCase = options.get("mask_name");
        Object camelCase = options.get("maskName");
        Object value = snakeCase == null ? camelCase : snakeCase;
        return value == null || Boolean.parseBoolean(String.valueOf(value));
    }

    private int nextNameIndex(List<PiiEntityDto> entities, String maskedText) {
        int maxIndex = 0;
        for (PiiEntityDto entity : entities) {
            if ("NAME".equalsIgnoreCase(entity.type()) && entity.mask() != null) {
                Matcher matcher = NAME_MASK_PATTERN.matcher(entity.mask());
                if (matcher.matches()) {
                    maxIndex = Math.max(maxIndex, Integer.parseInt(matcher.group(1)));
                } else {
                    maxIndex += 1;
                }
            }
        }

        Matcher matcher = NAME_MASK_PATTERN.matcher(maskedText);
        while (matcher.find()) {
            maxIndex = Math.max(maxIndex, Integer.parseInt(matcher.group(1)));
        }
        return maxIndex + 1;
    }

    private record NameMatch(int start, int end, String value) {
        boolean overlaps(int otherStart, int otherEnd) {
            return start < otherEnd && otherStart < end;
        }
    }

    public static class PiiMaskingException extends RuntimeException {
        public PiiMaskingException(String message) {
            super(message);
        }
    }
}
