package com.aics.backend.ai.controller;

import com.aics.backend.ai.dto.AiDocumentUploadIndexResponse;
import com.aics.backend.ai.service.AiDocumentUploadService;
import com.aics.backend.global.response.ApiResponse;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

@RestController
@RequestMapping("/api/v1/knowledge/documents")
public class AiDocumentController {

    private final AiDocumentUploadService aiDocumentUploadService;

    public AiDocumentController(AiDocumentUploadService aiDocumentUploadService) {
        this.aiDocumentUploadService = aiDocumentUploadService;
    }

    @PostMapping(value = "/index", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ApiResponse<AiDocumentUploadIndexResponse> uploadAndIndex(
            @RequestParam String title,
            @RequestParam String docType,
            @RequestParam MultipartFile file
    ) {
        return ApiResponse.success(aiDocumentUploadService.uploadAndIndex(title, docType, file));
    }
}
