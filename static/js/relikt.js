(() => {
  const csrf = () => {
    const el = document.querySelector("[name=csrfmiddlewaretoken]");
    if (el) return el.value;
    const m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : "";
  };

  const jsonHeaders = () => ({
    "X-Requested-With": "XMLHttpRequest",
    Accept: "application/json",
    "X-CSRFToken": csrf(),
  });

  async function postForm(form) {
    const res = await fetch(form.action, {
      method: "POST",
      headers: jsonHeaders(),
      body: new FormData(form),
      credentials: "same-origin",
    });
    const data = await res.json().catch(() => ({}));
    return { res, data };
  }

  // Catalog filters + pagination with history
  const filters = document.querySelector("[data-catalog-filters]");
  const grid = document.querySelector("[data-catalog-grid]");
  const pager = document.querySelector("[data-catalog-pager]");
  const loading = document.querySelector("[data-catalog-loading]");
  const errEl = document.querySelector("[data-catalog-error]");
  const countEl = document.querySelector("[data-result-count]");

  async function loadCatalog(url, push) {
    if (!grid) return;
    loading && (loading.hidden = false);
    errEl && (errEl.hidden = true);
    try {
      const res = await fetch(url, { headers: jsonHeaders(), credentials: "same-origin" });
      if (!res.ok) throw new Error("catalog " + res.status);
      const data = await res.json();
      grid.innerHTML = data.html || "";
      if (pager) pager.innerHTML = data.pagination || "";
      if (countEl && data.result_count != null) countEl.textContent = data.result_count;
      if (push) history.pushState({ catalog: true }, "", url);
      bindPager();
    } catch (e) {
      if (errEl) {
        errEl.hidden = false;
        errEl.textContent = "Не вдалося оновити каталог.";
      }
    } finally {
      loading && (loading.hidden = true);
    }
  }

  function bindPager() {
    document.querySelectorAll("[data-catalog-pagination] a").forEach((a) => {
      a.addEventListener("click", (ev) => {
        ev.preventDefault();
        loadCatalog(a.href, true);
      });
    });
  }

  if (filters && grid) {
    filters.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const url = filters.action + "?" + new URLSearchParams(new FormData(filters)).toString();
      loadCatalog(url, true);
    });
    bindPager();
    window.addEventListener("popstate", () => loadCatalog(location.href, false));
  }

  // Wishlist
  document.addEventListener("submit", async (ev) => {
    const form = ev.target.closest("[data-wishlist-form]");
    if (!form) return;
    ev.preventDefault();
    const { res, data } = await postForm(form);
    if (!res.ok || !data.ok) return;
    const btn = form.querySelector("[data-wishlist-btn]");
    if (btn && data.label) btn.textContent = data.label;
    document.querySelectorAll("[data-wishlist-count]").forEach((el) => {
      el.hidden = false;
      el.textContent = data.wishlist_count;
    });
  });

  // Orders
  document.addEventListener("submit", async (ev) => {
    const form = ev.target.closest("[data-order-form]");
    if (!form) return;
    ev.preventDefault();
    const { res, data } = await postForm(form);
    const msg = form.parentElement.querySelector("[data-order-msg]");
    if (!res.ok || !data.ok) {
      if (msg) {
        msg.hidden = false;
        msg.className = "flash flash-error";
        msg.textContent = data.error || "Помилка замовлення";
      }
      return;
    }
    const stock = document.querySelector("[data-stock]");
    if (stock && data.stock != null) stock.textContent = data.stock;
    if (msg) {
      msg.hidden = false;
      msg.className = "flash flash-success";
      msg.innerHTML = `${data.message} <a href="${data.order_url}">Відкрити</a>`;
    }
  });

  // Reviews
  document.addEventListener("submit", async (ev) => {
    const form = ev.target.closest("[data-review-form]");
    if (!form) return;
    ev.preventDefault();
    form.querySelectorAll("[data-error-for]").forEach((el) => (el.textContent = ""));
    const { res, data } = await postForm(form);
    const msg = form.querySelector("[data-review-msg]");
    if (!res.ok || !data.ok) {
      if (data.errors) {
        Object.entries(data.errors).forEach(([k, v]) => {
          const el = form.querySelector(`[data-error-for="${k}"]`);
          if (el) el.textContent = Array.isArray(v) ? v.join(" ") : String(v);
        });
      }
      if (msg) {
        msg.hidden = false;
        msg.className = "flash flash-error";
        msg.textContent = data.error || "Помилка";
      }
      return;
    }
    const list = document.querySelector("[data-review-list]");
    const empty = list && list.querySelector("[data-reviews-empty]");
    if (empty) empty.remove();
    if (list && data.html) {
      const existing = list.querySelector(`[data-review-id="${data.review_id}"]`);
      if (existing) existing.outerHTML = data.html;
      else list.insertAdjacentHTML("afterbegin", data.html);
    }
    if (msg) {
      msg.hidden = false;
      msg.className = "flash flash-success";
      msg.textContent = data.message || "Збережено";
    }
  });

  // Dashboard overview refresh
  const overview = document.querySelector("[data-overview-stats]");
  if (overview) {
    // Writing into [data-amount] keeps the sibling currency <span> in place; a
    // whole-node textContent write would drop it and leave an unformatted value.
    const setStat = (key, value) => {
      if (value == null) return;
      const el = overview.querySelector(`[data-stat="${key}"]`);
      if (!el) return;
      const amount = el.querySelector("[data-amount]");
      (amount || el).textContent = value;
    };

    fetch(location.pathname, { headers: jsonHeaders(), credentials: "same-origin" })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data) return;
        setStat("order_count", data.order_count);
        setStat("total_spent", data.total_spent_display);
        setStat("wishlist_count", data.wishlist_count);
        setStat("review_count", data.review_count);
        setStat("avg_rating", data.avg_rating != null ? data.avg_rating : "—");
      })
      .catch(() => {});
  }
})();
