package com.aics.backend.ai.service;

import com.aics.backend.ai.dto.AiDocumentIndexResponse;
import com.aics.backend.ai.dto.AiDocumentUploadIndexResponse;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Locale;
import java.util.Set;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;

@Service
public class AiDocumentUploadService {

    private static final Set<String> SUPPORTED_EXTENSIONS = Set.of("txt", "md", "csv", "pdf");
    private static final DateTimeFormatter FILE_TIMESTAMP_FORMAT = DateTimeFormatter.ofPattern("yyyyMMddHHmmssSSS");

    private final AiService aiService;
    private final Path uploadDirectory;
    private final Long companyId;

    public AiDocumentUploadService(
            AiService aiService,
            @Value("${ai.fastapi.upload-dir:../ai-fastapi/data/uploads}") String uploadDirectory,
            @Value("${aics.ai.fastapi-company-id:1}") Long companyId
    ) {
        this.aiService = aiService;
        this.uploadDirectory = Path.of(uploadDirectory).toAbsolutePath().normalize();
        this.companyId = companyId;
    }

    public AiDocumentUploadIndexResponse uploadAndIndex(String title, String docType, MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw new IllegalArgumentException("업로드할 파일을 선택하세요.");
        }

        String originalFileName = StringUtils.cleanPath(file.getOriginalFilename() == null ? "document.txt" : file.getOriginalFilename());
        String extension = resolveExtension(originalFileName);
        if (!SUPPORTED_EXTENSIONS.contains(extension)) {
            throw new IllegalArgumentException("지원하지 않는 파일 형식입니다. txt, md, csv, pdf만 업로드할 수 있습니다.");
        }

        Long documentId = System.currentTimeMillis();
        Path savedPath = uploadDirectory.resolve(buildStoredFileName(documentId, originalFileName, extension)).normalize();
        if (!savedPath.startsWith(uploadDirectory)) {
            throw new IllegalArgumentException("유효하지 않은 파일 이름입니다.");
        }

        try {
            Files.createDirectories(uploadDirectory);
            file.transferTo(savedPath);
        } catch (IOException exception) {
            throw new UncheckedIOException("문서 파일 저장에 실패했습니다.", exception);
        }

        AiDocumentIndexResponse indexed = aiService.indexDocument(
                companyId,
                documentId,
                savedPath.toString(),
                title == null || title.isBlank() ? originalFileName : title.trim()
        );

        return new AiDocumentUploadIndexResponse(
                indexed.documentId(),
                title == null || title.isBlank() ? originalFileName : title.trim(),
                docType == null || docType.isBlank() ? "UNKNOWN" : docType.trim(),
                originalFileName,
                savedPath.toString(),
                indexed.status(),
                indexed.chunkCount(),
                indexed.sampleChunks()
        );
    }

    private String resolveExtension(String fileName) {
        int dotIndex = fileName.lastIndexOf('.');
        if (dotIndex < 0 || dotIndex == fileName.length() - 1) {
            return "";
        }
        return fileName.substring(dotIndex + 1).toLowerCase(Locale.ROOT);
    }

    private String buildStoredFileName(Long documentId, String originalFileName, String extension) {
        String baseName = originalFileName.replaceAll("\\.[^.]+$", "");
        String safeBaseName = baseName.replaceAll("[^a-zA-Z0-9._-]", "_");
        if (safeBaseName.isBlank()) {
            safeBaseName = "document";
        }
        String timestamp = LocalDateTime.now().format(FILE_TIMESTAMP_FORMAT);
        return documentId + "_" + timestamp + "_" + safeBaseName + "." + extension;
    }
}
