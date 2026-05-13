package com.aics.backend.billing.service;

import com.aics.backend.billing.entity.CreditLedger;
import com.aics.backend.billing.entity.TenantCreditBalance;
import com.aics.backend.billing.repository.CreditLedgerRepository;
import com.aics.backend.billing.repository.TenantCreditBalanceRepository;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.YearMonth;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class BillingService {

    private final TenantCreditBalanceRepository creditBalanceRepository;
    private final CreditLedgerRepository creditLedgerRepository;

    public BillingService(TenantCreditBalanceRepository creditBalanceRepository,
                         CreditLedgerRepository creditLedgerRepository) {
        this.creditBalanceRepository = creditBalanceRepository;
        this.creditLedgerRepository = creditLedgerRepository;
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

    public List<CreditLedger> getLedger(UUID tenantId) {
        return creditLedgerRepository.findByTenantId(tenantId);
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
}
