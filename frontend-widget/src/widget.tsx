import { Bot, MessageCircle, RefreshCcw, Send, ShieldCheck, UserRound, X } from "lucide-react";
import { KeyboardEvent, useEffect, useMemo, useRef, useState } from "react";
import { getConversationId, sendWidgetMessage } from "./api";
import type { ChatMessage, WidgetConfig } from "./types";
import "./styles.css";

const quickReplies = ["배송 언제 와요?", "환불 가능한가요?", "상담원 연결", "주문번호 20260509-1234 확인"];

export function Widget({ config }: { config: WidgetConfig }) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>(() => loadMessages(config.tenantId));
  const [input, setInput] = useState("");
  const [typing, setTyping] = useState(false);
  const [offline, setOffline] = useState(!navigator.onLine);
  const conversationId = useMemo(() => getConversationId(config.tenantId), [config.tenantId]);
  const scrollRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    localStorage.setItem(messageStorageKey(config.tenantId), JSON.stringify(messages.slice(-40)));
  }, [config.tenantId, messages]);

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

  async function submitMessage(text = input) {
    const trimmed = text.trim();
    if (!trimmed || typing) return;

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
    setMessages((current) => current.filter((item) => item.id !== message.id));
    void submitMessage(message.text);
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
            <div>
              <strong>AI 고객지원</strong>
              <span>{typing ? "답변 작성 중" : "보안 마스킹 활성"}</span>
            </div>
            <button className="aics-icon-button" onClick={() => setOpen(false)} aria-label="채팅 닫기">
              <X size={18} />
            </button>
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
  const Icon = message.role === "customer" ? UserRound : message.role === "ai" ? Bot : ShieldCheck;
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
  return [
    {
      id: "welcome",
      role: "ai",
      text: "안녕하세요. 배송, 교환, 환불, 상품 문의를 도와드릴게요.",
      createdAt: new Date().toISOString(),
      status: "sent"
    }
  ];
}

function messageStorageKey(tenantId: string) {
  return `aics-widget-messages-${tenantId}`;
}
