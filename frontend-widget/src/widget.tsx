import { Bot, MessageCircle, RefreshCcw, Send, ShieldCheck, UserRound, X } from "lucide-react";
import { KeyboardEvent, useEffect, useRef, useState } from "react";
import {
  closeConversation,
  fetchConversationMessages,
  getBackendConversationId,
  getConversationId,
  resetConversationId,
  sendWidgetMessage,
  setBackendConversationId
} from "./api";
import type { ChatMessage, ConversationMessage, WidgetConfig } from "./types";
import "./styles.css";

const quickReplies = ["배송 언제 와요?", "환불 가능한가요?", "상담원 연결", "주문번호 20260509-1234 확인"];
const CUSTOMER_IDLE_CLOSE_MS = 30 * 60 * 1000;
type ClosedConversationReason = "inactivity" | "customer";
type ClosedConversationState = {
  id: string;
  reason: ClosedConversationReason;
};

export function Widget({ config }: { config: WidgetConfig }) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>(() => loadMessages(config.tenantId));
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const [closing, setClosing] = useState(false);
  const [offline, setOffline] = useState(!navigator.onLine);
  const [conversationId, setConversationIdState] = useState(() => getConversationId(config.tenantId));
  const [backendConversationId, setBackendConversationIdState] = useState<string | null>(() => getBackendConversationId(config.tenantId));
  const [closedConversation, setClosedConversationState] = useState<ClosedConversationState | null>(() => loadClosedConversation(config.tenantId));
  const scrollRef = useRef<HTMLDivElement | null>(null);
  const isConversationClosed = Boolean(backendConversationId && closedConversation?.id === backendConversationId);

  useEffect(() => {
    localStorage.setItem(messageStorageKey(config.tenantId), JSON.stringify(messages.slice(-40)));
  }, [config.tenantId, messages]);

  useEffect(() => {
    setMessages(loadMessages(config.tenantId));
    setConversationIdState(getConversationId(config.tenantId));
    setBackendConversationIdState(getBackendConversationId(config.tenantId));
    setClosedConversationState(loadClosedConversation(config.tenantId));
  }, [config.tenantId]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, typing, open]);

  useEffect(() => {
    const handleOnline = () => setOffline(false);
    const handleOffline = () => setOffline(true);
    window.addEventListener("online", handleOnline);
    window.addEventListener("offline", handleOffline);
    return () => {
      window.removeEventListener("online", handleOnline);
      window.removeEventListener("offline", handleOffline);
    };
  }, []);

  useEffect(() => {
    if (!backendConversationId) return undefined;

    const sync = () => {
      void syncBackendMessages(backendConversationId);
    };
    sync();
    const intervalId = window.setInterval(sync, 3000);
    return () => window.clearInterval(intervalId);
  }, [backendConversationId, closedConversation, config]);

  useEffect(() => {
    if (!backendConversationId || isConversationClosed) return undefined;

    const lastSentMessage = [...messages]
      .reverse()
      .find((message) => message.id !== "welcome" && message.status === "sent");

    if (!lastSentMessage || lastSentMessage.role === "customer") return undefined;

    const elapsedMs = Date.now() - new Date(lastSentMessage.createdAt).getTime();
    const delayMs = Math.max(CUSTOMER_IDLE_CLOSE_MS - elapsedMs, 0);
    const timeoutId = window.setTimeout(() => {
      void closeForCustomerInactivity(backendConversationId);
    }, delayMs);

    return () => window.clearTimeout(timeoutId);
  }, [backendConversationId, isConversationClosed, messages]);

  async function submitMessage(text = input) {
    const trimmed = text.trim();
    if (!trimmed || typing || isConversationClosed) return;
    clearClosedConversation(config.tenantId);
    setClosedConversationState(null);

    const customerMessage: ChatMessage = {
      id: `customer_${Date.now()}`,
      role: "customer",
      text: trimmed,
      createdAt: new Date().toISOString(),
      status: "sending"
    };

    setMessages((current) => [...current, customerMessage]);
    setInput("");
    setTyping(true);

    try {
      const response = await sendWidgetMessage(config, conversationId, trimmed);
      const resolvedConversationId = response.conversationId ?? response.conversation_id;
      if (resolvedConversationId) {
        setBackendConversationId(config.tenantId, resolvedConversationId);
        setBackendConversationIdState(resolvedConversationId);
      }
      setMessages((current) => current.map((message) => (message.id === customerMessage.id ? { ...message, status: "sent" } : message)));
      const replyText =
        response.reply?.text ??
        (response.status === "HANDOFF" ? "상담원에게 연결 중입니다. 이전 대화 내용은 상담원에게 전달됩니다." : "문의가 접수되었습니다.");
      setMessages((current) => [
        ...current,
        {
          id: `ai_${Date.now()}`,
          role: response.status === "HANDOFF" ? "system" : "ai",
          text: replyText,
          createdAt: new Date().toISOString(),
          status: "sent"
        }
      ]);
      if (resolvedConversationId) {
        await syncBackendMessages(resolvedConversationId);
      }
    } catch (error) {
      setMessages((current) =>
        current
          .map((message) => (message.id === customerMessage.id ? { ...message, status: "failed" as const } : message))
          .concat({
            id: `system_${Date.now()}`,
            role: "system",
            text:
              error instanceof Error
                ? `메시지 전송에 실패했습니다. 다시 시도해주세요. (${error.message})`
                : "메시지 전송에 실패했습니다. 다시 시도해주세요.",
            createdAt: new Date().toISOString(),
            status: "sent" as const
          })
      );
    } finally {
      setTyping(false);
    }
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void submitMessage();
    }
  }

  function retryMessage(message: ChatMessage) {
    if (isConversationClosed) return;
    setMessages((current) => current.filter((item) => item.id !== message.id));
    void submitMessage(message.text);
  }

  async function syncBackendMessages(conversationIdToSync: string) {
    try {
      const backendMessages = await fetchConversationMessages(config, conversationIdToSync);
      const mapped = backendMessages.map(toChatMessage);
      const nextMessages = [welcomeMessage(), ...mapped];
      if (closedConversation?.id === conversationIdToSync) {
        nextMessages.push(closedMessage(conversationIdToSync, closedConversation.reason));
      }
      setMessages(nextMessages.slice(-60));
    } catch {
      // Keep local messages when polling fails.
    }
  }

  async function closeForCustomerInactivity(conversationIdToClose: string) {
    try {
      await closeConversation(config, conversationIdToClose);
    } catch {
      // The local closed state is still useful for the customer view; the next successful poll will reconcile.
    } finally {
      markConversationClosed(conversationIdToClose, "inactivity");
    }
  }

  async function closeByCustomer() {
    if (!backendConversationId || isConversationClosed || closing) return;
    setClosing(true);
    try {
      await closeConversation(config, backendConversationId);
      markConversationClosed(backendConversationId, "customer");
    } catch (error) {
      setMessages((current) =>
        current.concat({
          id: `system_close_failed_${Date.now()}`,
          role: "system",
          text:
            error instanceof Error
              ? `상담 종료에 실패했습니다. 잠시 후 다시 시도해주세요. (${error.message})`
              : "상담 종료에 실패했습니다. 잠시 후 다시 시도해주세요.",
          createdAt: new Date().toISOString(),
          status: "sent"
        })
      );
    } finally {
      setClosing(false);
    }
  }

  function markConversationClosed(conversationIdToClose: string, reason: ClosedConversationReason) {
    const nextClosedConversation = { id: conversationIdToClose, reason };
    saveClosedConversation(config.tenantId, nextClosedConversation);
    setClosedConversationState(nextClosedConversation);
    setMessages((current) => appendClosedMessage(current, conversationIdToClose, reason));
  }

  function startNewConversation() {
    const nextConversationId = resetConversationId(config.tenantId);
    clearClosedConversation(config.tenantId);
    setConversationIdState(nextConversationId);
    setBackendConversationIdState(null);
    setClosedConversationState(null);
    setMessages([welcomeMessage()]);
    setInput("");
    setTyping(false);
    setClosing(false);
  }

  const hasUnread = !open && messages.some((message) => message.role !== "customer");

  return (
    <div className={`aics-widget aics-widget--${config.position}`}>
      {open ? (
        <section className="aics-window" aria-label="AI customer support chat">
          <header className="aics-header">
            <div className="aics-avatar">
              <Bot size={20} />
            </div>
            <div className="aics-header-title">
              <strong>AI 고객지원</strong>
              <span>{isConversationClosed ? "상담 종료됨" : typing ? "답변 작성 중" : "보안 마스킹 활성"}</span>
            </div>
            <div className="aics-header-actions">
              {backendConversationId && !isConversationClosed ? (
                <button className="aics-end-button" onClick={() => void closeByCustomer()} disabled={closing}>
                  {closing ? "종료 중" : "상담 종료"}
                </button>
              ) : null}
              <button className="aics-icon-button" onClick={() => setOpen(false)} aria-label="채팅 닫기">
                <X size={18} />
              </button>
            </div>
          </header>

          {offline ? <div className="aics-banner">네트워크가 불안정합니다. 연결 후 다시 전송해주세요.</div> : null}

          <div className="aics-secure-line">
            <ShieldCheck size={15} />
            <span>개인정보는 AI 처리 전에 마스킹됩니다.</span>
          </div>

          <div className="aics-messages" ref={scrollRef} aria-live="polite">
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} onRetry={() => retryMessage(message)} />
            ))}
            {typing ? <TypingIndicator /> : null}
          </div>

          {isConversationClosed ? (
            <div className="aics-ended-panel">
              <span>상담이 종료되었습니다.</span>
              <button onClick={startNewConversation}>새 상담 시작</button>
            </div>
          ) : (
            <>
              <div className="aics-quick-replies">
                {quickReplies.map((reply) => (
                  <button key={reply} onClick={() => void submitMessage(reply)}>
                    {reply}
                  </button>
                ))}
              </div>

              <footer className="aics-composer">
                <textarea
                  value={input}
                  onChange={(event) => setInput(event.target.value.slice(0, 800))}
                  onKeyDown={handleKeyDown}
                  placeholder="문의 내용을 입력하세요"
                  rows={1}
                  aria-label="메시지 입력"
                />
                <button onClick={() => void submitMessage()} disabled={!input.trim() || typing} aria-label="메시지 보내기">
                  <Send size={18} />
                </button>
              </footer>
            </>
          )}
        </section>
      ) : (
        <button className="aics-launcher" onClick={() => setOpen(true)} aria-label="채팅 열기">
          <MessageCircle size={24} />
          {hasUnread ? <span className="aics-unread">1</span> : null}
        </button>
      )}
    </div>
  );
}

function MessageBubble({ message, onRetry }: { message: ChatMessage; onRetry: () => void }) {
  const Icon = message.role === "customer" || message.role === "agent" ? UserRound : message.role === "ai" ? Bot : ShieldCheck;
  return (
    <div className={`aics-message aics-message--${message.role}`}>
      <div className="aics-message-icon">
        <Icon size={15} />
      </div>
      <div className="aics-message-body">
        <p>{message.text}</p>
        <div className="aics-message-meta">
          <time>{new Date(message.createdAt).toLocaleTimeString("ko-KR", { hour: "2-digit", minute: "2-digit" })}</time>
          {message.status === "sending" ? <span>전송 중</span> : null}
          {message.status === "failed" ? (
            <button onClick={onRetry}>
              <RefreshCcw size={12} />
              다시 전송
            </button>
          ) : null}
        </div>
      </div>
    </div>
  );
}

function TypingIndicator() {
  return (
    <div className="aics-message aics-message--ai">
      <div className="aics-message-icon">
        <Bot size={15} />
      </div>
      <div className="aics-typing" aria-label="답변 작성 중">
        <span />
        <span />
        <span />
      </div>
    </div>
  );
}

function loadMessages(tenantId: string): ChatMessage[] {
  try {
    const stored = localStorage.getItem(messageStorageKey(tenantId));
    if (stored) return JSON.parse(stored) as ChatMessage[];
  } catch {
    localStorage.removeItem(messageStorageKey(tenantId));
  }
  return [welcomeMessage()];
}

function messageStorageKey(tenantId: string) {
  return `aics-widget-messages-${tenantId}`;
}

function closedConversationStorageKey(tenantId: string) {
  return `aics-widget-closed-conversation-${tenantId}`;
}

function legacyClosedByInactivityStorageKey(tenantId: string) {
  return `aics-widget-closed-by-inactivity-${tenantId}`;
}

function loadClosedConversation(tenantId: string): ClosedConversationState | null {
  const stored = localStorage.getItem(closedConversationStorageKey(tenantId));
  if (stored) {
    try {
      const parsed = JSON.parse(stored) as ClosedConversationState;
      if (parsed.id && (parsed.reason === "inactivity" || parsed.reason === "customer")) {
        return parsed;
      }
    } catch {
      localStorage.removeItem(closedConversationStorageKey(tenantId));
    }
  }

  const legacyInactivityId = localStorage.getItem(legacyClosedByInactivityStorageKey(tenantId));
  return legacyInactivityId ? { id: legacyInactivityId, reason: "inactivity" } : null;
}

function saveClosedConversation(tenantId: string, closedConversation: ClosedConversationState) {
  localStorage.setItem(closedConversationStorageKey(tenantId), JSON.stringify(closedConversation));
  localStorage.removeItem(legacyClosedByInactivityStorageKey(tenantId));
}

function clearClosedConversation(tenantId: string) {
  localStorage.removeItem(closedConversationStorageKey(tenantId));
  localStorage.removeItem(legacyClosedByInactivityStorageKey(tenantId));
}

function welcomeMessage(): ChatMessage {
  return {
    id: "welcome",
    role: "ai",
    text: "안녕하세요. 배송, 교환, 환불, 상품 문의를 도와드릴게요.",
    createdAt: new Date().toISOString(),
    status: "sent"
  };
}

function closedMessage(conversationId: string, reason: ClosedConversationReason): ChatMessage {
  return {
    id: `system_closed_${reason}_${conversationId}`,
    role: "system",
    text:
      reason === "inactivity"
        ? "30분 동안 추가 답변이 없어 상담이 자동 종료되었습니다. 새 상담을 시작하면 다시 도와드릴게요."
        : "고객 요청으로 상담이 종료되었습니다. 새 상담을 시작하면 다시 도와드릴게요.",
    createdAt: new Date().toISOString(),
    status: "sent"
  };
}

function appendClosedMessage(messages: ChatMessage[], conversationId: string, reason: ClosedConversationReason): ChatMessage[] {
  const id = `system_closed_${reason}_${conversationId}`;
  if (messages.some((message) => message.id === id)) {
    return messages;
  }
  return [...messages, closedMessage(conversationId, reason)];
}

function toChatMessage(message: ConversationMessage): ChatMessage {
  return {
    id: message.id,
    role: toChatRole(message.senderType),
    text: message.senderType === "CUSTOMER" ? message.rawMessageEncrypted || message.maskedMessage : message.maskedMessage,
    createdAt: message.createdAt,
    status: "sent"
  };
}

function toChatRole(senderType: ConversationMessage["senderType"]): ChatMessage["role"] {
  if (senderType === "CUSTOMER") return "customer";
  if (senderType === "HUMAN_AGENT" || senderType === "ADMIN") return "agent";
  if (senderType === "AI") return "ai";
  return "system";
}
