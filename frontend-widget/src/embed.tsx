import React from "react";
import ReactDOM from "react-dom/client";
import { Widget } from "./widget";
import type { WidgetConfig } from "./types";

declare global {
  interface Window {
    AICSWidget?: {
      init: (config?: Partial<WidgetConfig>) => void;
      destroy: () => void;
    };
    __AICS_WIDGET_CONFIG__?: Partial<WidgetConfig>;
  }
}

let root: ReactDOM.Root | null = null;

function resolveConfig(config?: Partial<WidgetConfig>): WidgetConfig {
  const script = document.currentScript as HTMLScriptElement | null;
  const dataset = script?.dataset ?? {};
  const merged = {
    ...window.__AICS_WIDGET_CONFIG__,
    tenantId: dataset.tenantId ?? window.__AICS_WIDGET_CONFIG__?.tenantId,
    widgetKey: dataset.widgetKey ?? window.__AICS_WIDGET_CONFIG__?.widgetKey,
    backendUrl: dataset.backendUrl ?? window.__AICS_WIDGET_CONFIG__?.backendUrl,
    locale: dataset.locale ?? window.__AICS_WIDGET_CONFIG__?.locale,
    position: dataset.position ?? window.__AICS_WIDGET_CONFIG__?.position,
    ...config
  };

  return {
    tenantId: merged.tenantId || "f10fd2fd-7156-450d-bd1a-6193f7c658ac",
    widgetKey: merged.widgetKey || "dev-widget-key-final",
    backendUrl: merged.backendUrl || "http://localhost:8080",
    locale: merged.locale || "ko-KR",
    position: merged.position === "bottom-left" ? "bottom-left" : "bottom-right",
    customerId: merged.customerId
  };
}

function init(config?: Partial<WidgetConfig>) {
  if (root) {
    root.unmount();
    root = null;
  }
  const mount = document.getElementById("aics-widget-root") ?? document.createElement("div");
  mount.id = "aics-widget-root";
  if (!mount.parentElement) {
    document.body.appendChild(mount);
  }
  root = ReactDOM.createRoot(mount);
  root.render(
    <React.StrictMode>
      <Widget config={resolveConfig(config)} />
    </React.StrictMode>
  );
}

function destroy() {
  root?.unmount();
  root = null;
  document.getElementById("aics-widget-root")?.remove();
}

window.AICSWidget = { init, destroy };

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", () => init(), { once: true });
} else {
  init();
}
