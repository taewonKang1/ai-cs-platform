import React from "react";
import ReactDOM from "react-dom/client";
import { Widget } from "./widget";
import type { WidgetConfig } from "./types";
import "./styles.css";

const demoConfig: WidgetConfig = {
  tenantId: "f10fd2fd-7156-450d-bd1a-6193f7c658ac",
  widgetKey: "dev-widget-key-final",
  backendUrl: import.meta.env.VITE_BACKEND_API_URL ?? "http://localhost:8080",
  locale: "ko-KR",
  position: "bottom-right"
};

function DemoPage() {
  return (
    <main className="store-demo">
      <nav className="store-nav">
        <strong>North Market</strong>
        <span>Spring delivery support demo</span>
      </nav>
      <section className="store-layout">
        <div className="store-visual">
          <div className="product-card">
            <span>LIVE</span>
            <strong>배송/환불 정책 테스트</strong>
          </div>
        </div>
        <div className="store-copy">
          <p className="store-eyebrow">Widget development page</p>
          <h1>쇼핑몰 페이지에 삽입된 웹챗을 테스트합니다.</h1>
          <p>
            우측 하단 위젯에서 메시지를 보내면 <code>/api/v1/messages/ingest</code>로 전송됩니다. Backend가 꺼져 있으면 안전한 오류
            상태와 재전송 버튼을 확인할 수 있습니다.
          </p>
        </div>
      </section>
      <Widget config={demoConfig} />
    </main>
  );
}

ReactDOM.createRoot(document.getElementById("root") as HTMLElement).render(
  <React.StrictMode>
    <DemoPage />
  </React.StrictMode>
);
