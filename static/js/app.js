"use strict";

/** Return the shared full-page loading overlay. */
function getPageLoader() {
    return document.querySelector("[data-page-loader]");
}

/** Show navigation feedback immediately while the next response is pending. */
function showPageLoader() {
    const loader = getPageLoader();
    if (!loader) {
        return;
    }

    loader.hidden = false;
    loader.setAttribute("aria-hidden", "false");
    document.body.classList.add("is-page-loading");
}

/** Reset the loader, including when a page is restored from browser history. */
function hidePageLoader() {
    const loader = getPageLoader();
    if (!loader) {
        return;
    }

    loader.hidden = true;
    loader.setAttribute("aria-hidden", "true");
    document.body.classList.remove("is-page-loading");
}

/** Add global loading feedback to internal links and form submissions. */
function setupPageLoadingIndicator() {
    if (!getPageLoader()) {
        return;
    }

    hidePageLoader();

    document.addEventListener("click", (event) => {
        if (
            event.defaultPrevented ||
            event.button !== 0 ||
            event.metaKey ||
            event.ctrlKey ||
            event.shiftKey ||
            event.altKey
        ) {
            return;
        }

        const link = event.target.closest("a[href]");
        if (
            !link ||
            link.hasAttribute("download") ||
            (link.target && link.target !== "_self")
        ) {
            return;
        }

        const target = new URL(link.href, window.location.href);
        if (
            target.origin !== window.location.origin ||
            !["http:", "https:"].includes(target.protocol)
        ) {
            return;
        }

        const isSameDocumentHash =
            target.pathname === window.location.pathname &&
            target.search === window.location.search &&
            Boolean(target.hash);
        if (isSameDocumentHash) {
            return;
        }

        showPageLoader();
    });

    document.addEventListener("submit", (event) => {
        if (event.defaultPrevented) {
            return;
        }

        const form = event.target;
        if (form.target && form.target !== "_self") {
            return;
        }

        showPageLoader();
    });

    window.addEventListener("beforeunload", showPageLoader);
    window.addEventListener("pageshow", hidePageLoader);
}

/** Register and update the root-scoped PWA worker as early as possible. */
async function registerServiceWorker() {
    if (!("serviceWorker" in navigator)) {
        return;
    }

    const workerUrl = document.body.dataset.serviceWorkerUrl;
    if (!workerUrl) {
        return;
    }

    try {
        const registration = await navigator.serviceWorker.register(workerUrl, {
            scope: "/",
            updateViaCache: "none",
        });
        await registration.update();
    } catch (error) {
        console.warn("Rahjou service worker registration failed.", error);
    }
}

/** Continue from the splash screen after its short presentation delay. */
function setupSplashRedirect() {
    const splash = document.querySelector("[data-splash-redirect-url]");
    if (!splash) {
        return;
    }

    const targetUrl = splash.dataset.splashRedirectUrl;
    const configuredDelay = Number.parseInt(
        splash.dataset.splashRedirectDelay,
        10,
    );
    const delay = Number.isFinite(configuredDelay) ? configuredDelay : 2500;

    if (targetUrl) {
        window.setTimeout(() => {
            showPageLoader();
            window.setTimeout(() => window.location.assign(targetUrl), 50);
        }, delay);
    }
}

/** Enable the visual password reveal control without submitting the form. */
function setupPasswordToggles() {
    document.querySelectorAll("[data-password-toggle]").forEach((button) => {
        button.addEventListener("click", () => {
            const group = button.closest(".input-group");
            const input = group?.querySelector("input");
            const icon = button.querySelector(".material-symbols-outlined");
            if (!input || !icon) {
                return;
            }

            const shouldReveal = input.type === "password";
            input.type = shouldReveal ? "text" : "password";
            icon.textContent = shouldReveal ? "visibility" : "visibility_off";
            button.setAttribute("aria-pressed", String(shouldReveal));
            button.setAttribute(
                "aria-label",
                shouldReveal ? "پنهان کردن رمز عبور" : "نمایش رمز عبور",
            );
        });
    });
}

/** Keep the sale request/prefactor segmented control accessible and visual only. */
function setupDocumentTypeSwitch() {
    const buttons = document.querySelectorAll("[data-document-type]");
    const input = document.querySelector("[data-document-type-input]");
    if (!buttons.length || !input) {
        return;
    }

    buttons.forEach((button) => {
        button.addEventListener("click", () => {
            buttons.forEach((candidate) => {
                const isSelected = candidate === button;
                candidate.classList.toggle("active", isSelected);
                candidate.setAttribute("aria-pressed", String(isSelected));
            });
            input.value = button.dataset.documentType;
        });
    });
}

setupPageLoadingIndicator();
registerServiceWorker();
setupSplashRedirect();
document.addEventListener("DOMContentLoaded", () => {
    setupPasswordToggles();
    setupDocumentTypeSwitch();
});


// Dues totals must not block initial dashboard rendering or be stored in browser caches.
(() => {
    'use strict';
    const card = document.querySelector('[data-dues-summary-url]');
    if (!card) return;
    const status = card.querySelector('[data-dues-status]');
    const retry = card.querySelector('[data-dues-retry]');
    const persian = value => String(value).replace(/\B(?=(\d{3})+(?!\d))/g, '٬').replace(/\d/g, d => '۰۱۲۳۴۵۶۷۸۹'[d]);
    let pending = false;
    async function load() {
        if (pending) return;
        pending = true;
        card.setAttribute('aria-busy', 'true');
        status.hidden = false;
        status.textContent = 'در حال دریافت خلاصه…';
        retry.hidden = true;
        const controller = new AbortController();
        const timeout = window.setTimeout(() => controller.abort(), 30000);
        try {
            const response = await fetch(card.dataset.duesSummaryUrl, {credentials:'same-origin', cache:'no-store', signal:controller.signal});
            if (!response.ok || response.redirected) throw new Error('Summary unavailable');
            const data = await response.json();
            if (!/^\d+$/.test(data.due_total) || !Number.isInteger(data.unpaid_factor_count) || data.unpaid_factor_count < 0) throw new Error('Invalid summary');
            card.querySelector('[data-dues-amount]').textContent = persian(data.due_total);
            card.querySelector('[data-dues-count]').textContent = persian(data.unpaid_factor_count);
            status.textContent = '';
            status.hidden = true;
        } catch (_) {
            status.textContent = 'خلاصه دریافت نشد؛ مشاهده سررسیدها از طریق کارت امکان‌پذیر است.';
            retry.hidden = false;
        } finally {
            window.clearTimeout(timeout);
            card.setAttribute('aria-busy', 'false');
            pending = false;
        }
    }
    retry.addEventListener('click', load);
    load();
})();


// Shared confirmation for the prospect-to-customer form; all writes remain POST/CSRF protected.
document.addEventListener('submit', event => {
    const prompt = event.target.dataset.confirm;
    if (prompt && !window.confirm(prompt)) event.preventDefault();
});
