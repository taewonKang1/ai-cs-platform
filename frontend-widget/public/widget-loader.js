(function () {
  var currentScript = document.currentScript;
  var src = currentScript && currentScript.src ? currentScript.src : "";
  var base = src ? src.slice(0, src.lastIndexOf("/") + 1) : "/";
  var existingConfig = window.__AICS_WIDGET_CONFIG__ || {};

  window.__AICS_WIDGET_CONFIG__ = {
    tenantId: currentScript && currentScript.dataset.tenantId ? currentScript.dataset.tenantId : existingConfig.tenantId,
    widgetKey: currentScript && currentScript.dataset.widgetKey ? currentScript.dataset.widgetKey : existingConfig.widgetKey,
    backendUrl: currentScript && currentScript.dataset.backendUrl ? currentScript.dataset.backendUrl : existingConfig.backendUrl,
    locale: currentScript && currentScript.dataset.locale ? currentScript.dataset.locale : existingConfig.locale,
    position: currentScript && currentScript.dataset.position ? currentScript.dataset.position : existingConfig.position
  };

  if (!document.querySelector('link[data-aics-widget-style="true"]')) {
    var link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = base + "style.css";
    link.dataset.aicsWidgetStyle = "true";
    document.head.appendChild(link);
  }

  if (!document.querySelector('script[data-aics-widget-bundle="true"]')) {
    var script = document.createElement("script");
    script.src = base + "widget.iife.js";
    script.async = true;
    script.dataset.aicsWidgetBundle = "true";
    document.head.appendChild(script);
  }
})();
