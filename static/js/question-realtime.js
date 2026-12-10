"use strict";

(() => {
  const list = document.getElementById("answers-list");
  if (!list) return;

  const { questionId, page, refreshUrl, tokenUrl, wsUrl } = list.dataset;
  const status = document.getElementById("realtime-status");
  const alert = document.getElementById("new-answer-alert");
  const firstPage = page === "1";
  let count = Number(list.dataset.count);
  let pending = false;
  let refreshing = false;
  let actionRevision = 0;
  let retryTimer;

  function showStatus(message = "") {
    status.textContent = message;
    status.hidden = !message;
  }

  if (typeof Centrifuge === "undefined") {
    showStatus("Обновление ответов в реальном времени недоступно.");
    return;
  }

  async function getJSON(url) {
    const response = await fetch(url, {
      headers: { Accept: "application/json" },
      credentials: "same-origin",
      cache: "no-store",
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    return response.json();
  }

  const endpoint = new URL(refreshUrl, window.location.href);
  endpoint.searchParams.set("page", page);

  function updateCount(nextCount) {
    count = nextCount;
    list.dataset.count = String(count);
    document.getElementById("answers").textContent = `Ответы (${count})`;
    document.getElementById("answer-count-link").textContent = `Ответов: ${count}`;
  }

  async function refresh() {
    if (refreshing || !pending || list.querySelector("[data-action-pending]")) return;
    clearTimeout(retryTimer);
    retryTimer = undefined;
    refreshing = true;
    pending = false;
    const revision = actionRevision;
    try {
      const payload = await getJSON(endpoint);
      if (!Number.isSafeInteger(payload.count) || payload.count < 0 ||
          (firstPage && typeof payload.html !== "string")) {
        throw new Error("Invalid answer list");
      }
      // Do not replace a form during a vote or accepted-answer request,
      // or apply a snapshot fetched before that request finished.
      if (revision !== actionRevision || list.querySelector("[data-action-pending]")) {
        pending = true;
        return;
      }

      if (firstPage) {
        list.innerHTML = payload.html;
      } else if (payload.count > count) {
        alert.hidden = false;
      }
      updateCount(payload.count);
      showStatus();
    } catch (error) {
      console.warn("Не удалось обновить ответы", error);
      showStatus("Не удалось обновить ответы. Повторяем попытку…");
      pending = true;
      retryTimer = setTimeout(() => {
        retryTimer = undefined;
        void refresh();
      }, 3000);
      return;
    } finally {
      refreshing = false;
      if (pending && !retryTimer && !list.querySelector("[data-action-pending]")) {
        queueMicrotask(refresh);
      }
    }
  }

  // Reset the retry handle when a new event requests an immediate refresh.
  function scheduleRefresh() {
    clearTimeout(retryTimer);
    retryTimer = undefined;
    pending = true;
    void refresh();
  }

  document.addEventListener("answer-action-settled", () => {
    actionRevision += 1;
    if (pending) scheduleRefresh();
  });

  const websocketUrl = new URL(wsUrl || "/connection/websocket", window.location.href);
  if (websocketUrl.protocol === "http:") websocketUrl.protocol = "ws:";
  if (websocketUrl.protocol === "https:") websocketUrl.protocol = "wss:";

  const client = new Centrifuge(websocketUrl.href, {
    getToken: async () => {
      const { token } = await getJSON(tokenUrl);
      if (typeof token !== "string" || !token) throw new Error("Missing token");
      return token;
    },
  });

  const subscription = client.newSubscription(`question:${questionId}`);
  subscription.on("publication", ({ data }) => {
    if (data?.type === "new_answer" && String(data.question_id) === questionId) {
      scheduleRefresh();
    }
  });
  // Reconcile with PostgreSQL on initial subscription and after a reconnect.
  subscription.on("subscribed", scheduleRefresh);
  client.on("disconnected", () => showStatus("Соединение с сервером обновлений потеряно."));
  subscription.on("error", () => showStatus("Не удалось подписаться на обновления ответов."));
  subscription.subscribe();
  client.connect();
})();
