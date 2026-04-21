/**
 * iad AI Chat Widget — Embeddable drop-in script
 * Usage: <script src="https://yourdomain.com/embed.js"></script>
 *
 * Optional config (set before the script tag):
 *   window.iadAIConfig = { apiBase: "https://yourdomain.com", primaryColor: "#F5A623" }
 */
(function () {
  "use strict";

  const cfg = window.iadAIConfig || {};
  const API_BASE = cfg.apiBase || (window.location.protocol + "//" + window.location.host);
  const GOLD     = cfg.primaryColor || "#F5A623";
  const NAVY     = cfg.navyColor    || "#0D1B2A";

  // Inject styles
  const styleEl = document.createElement("style");
  styleEl.textContent = `
    #iad-launcher {
      position: fixed; bottom: 24px; right: 24px;
      width: 56px; height: 56px;
      background: ${NAVY}; border: 2px solid ${GOLD};
      border-radius: 50%; cursor: pointer;
      display: flex; align-items: center; justify-content: center;
      box-shadow: 0 4px 20px rgba(13,27,42,0.4);
      z-index: 9998; transition: transform .2s, background .2s;
    }
    #iad-launcher:hover { transform: scale(1.1); background: #162435; }
    #iad-launcher svg { width: 26px; height: 26px; fill: #fff; }
    #iad-unread {
      position: absolute; top: -4px; right: -4px;
      width: 18px; height: 18px; background: ${GOLD};
      border-radius: 50%; font-size: 11px; font-weight: 700;
      color: ${NAVY}; display: flex; align-items: center; justify-content: center;
    }
    #iad-popup {
      position: fixed; bottom: 92px; right: 24px;
      width: 380px; height: 560px; z-index: 9999;
      border-radius: 16px; overflow: hidden;
      box-shadow: 0 8px 32px rgba(13,27,42,0.25);
      transform: scale(0.9) translateY(20px); opacity: 0;
      pointer-events: none; transition: transform .25s ease, opacity .25s ease;
      border: none;
    }
    #iad-popup.iad-open {
      transform: scale(1) translateY(0); opacity: 1; pointer-events: all;
    }
    @media (max-width: 440px) {
      #iad-popup {
        bottom: 0; right: 0; left: 0; width: 100%; height: 100vh;
        border-radius: 0;
      }
    }
  `;
  document.head.appendChild(styleEl);

  // Launcher button
  const launcher = document.createElement("div");
  launcher.id = "iad-launcher";
  launcher.setAttribute("title", "Hablar con iad AI");
  launcher.innerHTML = `
    <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg">
      <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm-2 12H6v-2h12v2zm0-3H6V9h12v2zm0-3H6V6h12v2z"/>
    </svg>
    <div id="iad-unread" style="display:none">1</div>
  `;
  document.body.appendChild(launcher);

  // Iframe popup
  const popup = document.createElement("iframe");
  popup.id = "iad-popup";
  popup.src = API_BASE + "/";
  popup.title = "iad AI Asistente";
  popup.allow = "microphone";
  document.body.appendChild(popup);

  // Toggle
  let isOpen = false;
  let hasOpened = false;

  launcher.addEventListener("click", () => {
    isOpen = !isOpen;
    popup.classList.toggle("iad-open", isOpen);

    // Hide unread badge on open
    if (isOpen) {
      document.getElementById("iad-unread").style.display = "none";
      if (!hasOpened) {
        hasOpened = true;
        // Focus the iframe input after transition
        setTimeout(() => {
          try { popup.contentWindow.document.getElementById("chat-input")?.focus(); } catch {}
        }, 300);
      }
    }
  });

  // Show unread badge after 3s if user hasn't opened yet
  setTimeout(() => {
    if (!hasOpened) {
      const badge = document.getElementById("iad-unread");
      if (badge) badge.style.display = "flex";
    }
  }, 3000);

})();
