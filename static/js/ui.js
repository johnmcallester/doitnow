(() => {
    "use strict";
    const duration = 5000;

    function initialiseToast(toast) {
        let remaining = duration;
        let startedAt = 0;
        let timeoutId = null;
        let paused = false;
        const bar = toast.querySelector(".toast-progress");
        if (!bar) return;

        const dismiss = () => {
            toast.classList.add("is-leaving");
            window.setTimeout(() => toast.remove(), 180);
        };
        const start = () => {
            if (paused || !toast.isConnected) return;
            startedAt = performance.now();
            bar.style.transition = `width ${remaining}ms linear`;
            requestAnimationFrame(() => { bar.style.width = "0%"; });
            timeoutId = window.setTimeout(dismiss, remaining);
        };
        const pause = () => {
            if (paused) return;
            paused = true;
            window.clearTimeout(timeoutId);
            remaining = Math.max(0, remaining - (performance.now() - startedAt));
            bar.style.transition = "none";
            bar.style.width = `${(remaining / duration) * 100}%`;
        };
        const resume = () => {
            if (!paused || remaining <= 0) return;
            paused = false;
            start();
        };

        toast.addEventListener("mouseenter", pause);
        toast.addEventListener("mouseleave", resume);
        toast.addEventListener("focusin", pause);
        toast.addEventListener("focusout", event => {
            if (!toast.contains(event.relatedTarget)) resume();
        });
        const close = toast.querySelector(".toast-close");
        if (close) close.addEventListener("click", dismiss);
        start();
    }

    document.addEventListener("DOMContentLoaded", () => {
        document.querySelectorAll("[data-toast]").forEach(initialiseToast);
    });
})();
