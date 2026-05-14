package com.aics.backend.ai.dto;

import java.util.List;

public record AiDocumentUploadIndexResponse(
        Long documentId,
        String title,
        String docType,
        String fileName,
        String filePath,
        String status,
        Integer chunkCount,
        List<String> sampleChunks
) {
}
