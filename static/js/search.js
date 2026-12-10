"use strict";

(() => {
  const input = document.getElementById("search");
  const panel = document.getElementById("search-suggestions");
  const status = document.getElementById("search-status");
  if (!input || !panel || !status) return;

  const form = input.form;
  let timer;
  let controller;
  let revision = 0;

  function closePanel() {
    clearTimeout(timer);
    controller?.abort();
    revision += 1;
    panel.hidden = true;
    panel.replaceChildren();
    status.textContent = "";
  }

  function showMessage(message) {
    const item = document.createElement("div");
    item.className = "list-group-item text-body-secondary small";
    item.textContent = message;
    panel.replaceChildren(item);
    panel.hidden = false;
    status.textContent = message;
  }

  async function fetchSuggestions(query, version) {
    const request = new AbortController();
    controller = request;
    const url = new URL(input.dataset.suggestionsUrl, window.location.href);
    url.searchParams.set("q", query);
    try {
      const response = await fetch(url, {
        signal: request.signal,
        headers: { Accept: "application/json" },
      });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const { results } = await response.json();
      if (version !== revision) return;
      if (!results.length) {
        showMessage("Ничего не найдено.");
        return;
      }
      panel.replaceChildren();
      for (const result of results) {
        const link = document.createElement("a");
        link.className = "list-group-item list-group-item-action";
        link.href = result.url;
        link.textContent = result.title;
        panel.append(link);
      }
      panel.hidden = false;
      status.textContent = `Найдено подсказок: ${results.length}`;
    } catch (error) {
      if (error.name !== "AbortError" && version === revision) {
        showMessage("Не удалось загрузить подсказки.");
      }
    }
  }

  function scheduleSuggestions() {
    closePanel();
    const query = input.value.trim();
    if (query.length < 2) return;
    const version = revision;
    timer = setTimeout(() => fetchSuggestions(query, version), 300);
  }

  input.addEventListener("input", (event) => {
    if (!event.isComposing) scheduleSuggestions();
  });
  input.addEventListener("compositionend", scheduleSuggestions);
  input.addEventListener("focus", scheduleSuggestions);
  form.addEventListener("focusout", (event) => {
    if (!form.contains(event.relatedTarget)) closePanel();
  });
  form.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      event.preventDefault();
      input.focus();
      closePanel();
    }
    if (panel.hidden) return;
    const links = [...panel.querySelectorAll("a")];
    if (!links.length) return;
    const current = links.indexOf(document.activeElement);
    if (event.key === "ArrowDown") {
      event.preventDefault();
      links[(current + 1) % links.length].focus();
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      if (current <= 0) input.focus();
      else links[current - 1].focus();
    }
  });
  form.addEventListener("submit", closePanel);
  document.addEventListener("pointerdown", (event) => {
    if (!form.contains(event.target)) closePanel();
  });
})();
