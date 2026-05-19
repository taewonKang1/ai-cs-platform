package com.aics.backend.billing.service;

import com.aics.backend.billing.entity.CreditLedger;
import com.aics.backend.billing.entity.TenantCreditBalance;
import com.aics.backend.billing.repository.CreditLedgerRepository;
import com.aics.backend.billing.repository.TenantCreditBalanceRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.YearMonth;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class BillingService {

    private static final BigDecimal BASE_MESSAGE_CREDIT = new BigDecimal("1.00");
    private static final BigDecimal AI_REPLY_CREDIT = new BigDecimal("2.00");
    private static final BigDecimal HANDOFF_CREDIT = new BigDecimal("0.50");
    private static final BigDecimal PII_ENTITY_CREDIT = new BigDecimal("0.10");
    private static final BigDecimal TEXT_BLOCK_CREDIT = new BigDecimal("0.25");
    private static final int TEXT_BLOCK_SIZE = 1000;

    private final TenantCreditBalanceRepository creditBalanceRepository;
    private final CreditLedgerRepository creditLedgerRepository;
    private final String defaultPlanId;
    private final BigDecimal defaultIncludedCredits;

    public BillingService(TenantCreditBalanceRepository creditBalanceRepository,
                          CreditLedgerRepository creditLedgerRepository,
                          @Value("${aics.billing.default-plan-id:DEVELOPMENT}") String defaultPlanId,
                          @Value("${aics.billing.default-included-credits:10000}") BigDecimal defaultIncludedCredits) {
        this.creditBalanceRepository = creditBalanceRepository;
        this.creditLedgerRepository = creditLedgerRepository;
        this.defaultPlanId = defaultPlanId;
        this.defaultIncludedCredits = defaultIncludedCredits;
    }

    // Credit Pre-Auth: 메시지 수신 시 예상 비용을 미리 예약
    public CreditLedger preAuthCredit(UUID tenantId, UUID conversationId, UUID messageId, BigDecimal estimatedCredit) {
        // 잔액 확인
        Optional<TenantCreditBalance> balanceOpt = creditBalanceRepository.findById(tenantId);
        if (balanceOpt.isEmpty()) {
            return null; // 잔액 정보 없음 → 거부
        }

        TenantCreditBalance balance = balanceOpt.get();
        if (balance.getRemainingCredits().compareTo(estimatedCredit) < 0) {
            return null; // 잔액 부족 → 거부
        }

        // Credit 예약
        CreditLedger ledger = new CreditLedger();
        ledger.setTenantId(tenantId);
        ledger.setConversationId(conversationId);
        ledger.setMessageId(messageId);
        ledger.setEventType("MESSAGE_INGEST");
        ledger.setReservedCredit(estimatedCredit);
        ledger.setStatus(CreditLedger.CreditLedgerStatus.RESERVED);
        ledger.setCreatedAt(LocalDateTime.now());

        return creditLedgerRepository.save(ledger);
    }

    // Credit Settlement: 실제 사용량을 정산하고 차액 처리
    public void settleCredit(UUID ledgerId, BigDecimal actualCredit) {
        CreditLedger ledger = creditLedgerRepository.findById(ledgerId).orElseThrow();
        BigDecimal reserved = ledger.getReservedCredit();

        // 실제 비용이 예약된 비용보다 적으면 차액 환불
        if (actualCredit.compareTo(reserved) < 0) {
            BigDecimal refund = reserved.subtract(actualCredit);
            ledger.setSettledCredit(actualCredit);
            ledger.setStatus(CreditLedger.CreditLedgerStatus.SETTLED);
            creditLedgerRepository.save(ledger);

            // 잔액 업데이트
            TenantCreditBalance balance = creditBalanceRepository.findById(ledger.getTenantId()).orElseThrow();
            balance.setUsedCredits(balance.getUsedCredits().subtract(refund));
            balance.setRemainingCredits(balance.getRemainingCredits().add(refund));
            creditBalanceRepository.save(balance);
        } else {
            ledger.setSettledCredit(actualCredit);
            ledger.setStatus(CreditLedger.CreditLedgerStatus.SETTLED);
            creditLedgerRepository.save(ledger);
        }

        // 잔액 업데이트
        TenantCreditBalance balance = creditBalanceRepository.findById(ledger.getTenantId()).orElseThrow();
        balance.setUsedCredits(balance.getUsedCredits().add(actualCredit));
        balance.setRemainingCredits(balance.getRemainingCredits().subtract(actualCredit));

        // 상태 업데이트: 70%, 90%, 100%
        BigDecimal totalCredits = balance.getIncludedCredits().add(balance.getPurchasedCredits());
        BigDecimal usagePercentage = balance.getUsedCredits().divide(totalCredits, 2, java.math.RoundingMode.HALF_UP).multiply(new BigDecimal(100));

        if (usagePercentage.compareTo(new BigDecimal(100)) >= 0) {
            balance.setStatus(TenantCreditBalance.CreditStatus.EXHAUSTED);
        } else if (usagePercentage.compareTo(new BigDecimal(90)) >= 0) {
            balance.setStatus(TenantCreditBalance.CreditStatus.WARNING);
        } else {
            balance.setStatus(TenantCreditBalance.CreditStatus.ACTIVE);
        }

        balance.setUpdatedAt(LocalDateTime.now());
        creditBalanceRepository.save(balance);
    }

    public Optional<TenantCreditBalance> getBalance(UUID tenantId) {
        return creditBalanceRepository.findById(tenantId);
    }

    public boolean isCreditExhausted(UUID tenantId) {
        return getBalance(tenantId)
                .map(balance -> balance.getStatus() == TenantCreditBalance.CreditStatus.EXHAUSTED
                        || balance.getRemainingCredits() == null
                        || balance.getRemainingCredits().compareTo(BigDecimal.ZERO) <= 0)
                .orElse(false);
    }

    public List<CreditLedger> getLedger(UUID tenantId) {
        return creditLedgerRepository.findByTenantIdOrderByCreatedAtDesc(tenantId);
    }

    @Transactional
    public CreditLedger chargeMessageUsage(UUID tenantId,
                                           UUID conversationId,
                                           UUID messageId,
                                           String eventType,
                                           String customerText,
                                           String aiReply,
                                           int piiEntityCount,
                                           boolean aiGenerated) {
        BigDecimal credit = calculateMessageCredit(customerText, aiReply, piiEntityCount, aiGenerated);
        TenantCreditBalance balance = getOrCreateBalanceForUpdate(tenantId);

        CreditLedger ledger = new CreditLedger();
        ledger.setTenantId(tenantId);
        ledger.setConversationId(conversationId);
        ledger.setMessageId(messageId);
        ledger.setEventType(eventType);
        ledger.setReservedCredit(BigDecimal.ZERO.setScale(2, RoundingMode.HALF_UP));
        ledger.setSettledCredit(credit);
        ledger.setStatus(CreditLedger.CreditLedgerStatus.SETTLED);
        ledger.setCreatedAt(LocalDateTime.now());
        CreditLedger savedLedger = creditLedgerRepository.save(ledger);

        balance.setUsedCredits(balance.getUsedCredits().add(credit).setScale(2, RoundingMode.HALF_UP));
        balance.setRemainingCredits(balance.getRemainingCredits().subtract(credit).setScale(2, RoundingMode.HALF_UP));
        updateCreditStatus(balance);
        balance.setUpdatedAt(LocalDateTime.now());
        creditBalanceRepository.save(balance);
        return savedLedger;
    }

    public BigDecimal calculateMessageCredit(String customerText, String aiReply, int piiEntityCount, boolean aiGenerated) {
        int textLength = safeLength(customerText) + safeLength(aiReply);
        int textBlocks = Math.max(1, (int) Math.ceil((double) textLength / TEXT_BLOCK_SIZE));
        BigDecimal usageCredit = BASE_MESSAGE_CREDIT
                .add(aiGenerated ? AI_REPLY_CREDIT : HANDOFF_CREDIT)
                .add(PII_ENTITY_CREDIT.multiply(BigDecimal.valueOf(Math.max(0, piiEntityCount))))
                .add(TEXT_BLOCK_CREDIT.multiply(BigDecimal.valueOf(textBlocks)));
        return usageCredit.setScale(2, RoundingMode.HALF_UP);
    }

    public TenantCreditBalance initializeBalance(UUID tenantId, String planId, BigDecimal includedCredits) {
        YearMonth currentMonth = YearMonth.now();
        TenantCreditBalance balance = new TenantCreditBalance();
        balance.setTenantId(tenantId);
        balance.setPlanId(planId);
        balance.setIncludedCredits(includedCredits);
        balance.setPurchasedCredits(BigDecimal.ZERO);
        balance.setUsedCredits(BigDecimal.ZERO);
        balance.setRemainingCredits(includedCredits);
        balance.setBillingPeriodStart(currentMonth.atDay(1));
        balance.setBillingPeriodEnd(currentMonth.atEndOfMonth());
        balance.setStatus(TenantCreditBalance.CreditStatus.ACTIVE);
        balance.setUpdatedAt(LocalDateTime.now());
        return creditBalanceRepository.save(balance);
    }

    private TenantCreditBalance getOrCreateBalanceForUpdate(UUID tenantId) {
        return creditBalanceRepository.findByTenantIdForUpdate(tenantId)
                .orElseGet(() -> initializeBalance(tenantId, defaultPlanId, defaultIncludedCredits));
    }

    private void updateCreditStatus(TenantCreditBalance balance) {
        BigDecimal totalCredits = balance.getIncludedCredits().add(balance.getPurchasedCredits());
        if (totalCredits.compareTo(BigDecimal.ZERO) <= 0 || balance.getRemainingCredits().compareTo(BigDecimal.ZERO) <= 0) {
            balance.setStatus(TenantCreditBalance.CreditStatus.EXHAUSTED);
            return;
        }

        BigDecimal usagePercentage = balance.getUsedCredits()
                .divide(totalCredits, 4, RoundingMode.HALF_UP)
                .multiply(new BigDecimal("100"));

        if (usagePercentage.compareTo(new BigDecimal("100")) >= 0) {
            balance.setStatus(TenantCreditBalance.CreditStatus.EXHAUSTED);
        } else if (usagePercentage.compareTo(new BigDecimal("90")) >= 0) {
            balance.setStatus(TenantCreditBalance.CreditStatus.WARNING);
        } else {
            balance.setStatus(TenantCreditBalance.CreditStatus.ACTIVE);
        }
    }

    private int safeLength(String value) {
        return value == null ? 0 : value.length();
    }
}
