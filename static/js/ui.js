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
        toast.querySelector(".toast-close")?.addEventListener("click", dismiss);
        start();
    }

    function initialiseThreadManagement() {
        // Menus use delegated events so they still work if thread cards are rendered
        // or replaced after this script initializes. Dialog support is optional.
        const backdrop = document.querySelector("[data-thread-dialog-backdrop]");
        const dialog = backdrop?.querySelector(".thread-dialog");
        const title = dialog?.querySelector("#threadDialogTitle");
        const description = dialog?.querySelector("#threadDialogDescription");
        const renameForm = dialog?.querySelector("[data-rename-form]");
        const deleteForm = dialog?.querySelector("[data-delete-form]");
        const renameInput = dialog?.querySelector("#threadRenameInput");
        const deleteTitle = dialog?.querySelector("[data-delete-title]");
        let activeMenu = null;
        let dialogReturnFocus = null;

        const menuItems = menu => Array.from(menu.querySelectorAll('button:not(:disabled)'));
        const closeMenu = (restoreFocus = false) => {
            if (!activeMenu) return;
            const wrap = activeMenu.closest(".thread-menu-wrap");
            const trigger = wrap?.querySelector(".thread-menu-trigger");
            activeMenu.hidden = true;
            trigger?.setAttribute("aria-expanded", "false");
            activeMenu = null;
            if (restoreFocus) trigger?.focus();
        };

        const openDialog = (mode, action) => {
            if (!backdrop || !dialog || !renameForm || !deleteForm) return;
            dialogReturnFocus = action;
            closeMenu(false);
            if (mode === "rename") {
                title.textContent = "Rename conversation";
                description.textContent = "Choose a clear title so this conversation is easy to find later.";
                renameForm.action = action.dataset.renameUrl;
                renameInput.value = action.dataset.currentTitle || "";
                renameForm.hidden = false;
                deleteForm.hidden = true;
            } else {
                title.textContent = "Delete conversation?";
                description.textContent = "Review this action before you continue.";
                deleteForm.action = action.dataset.deleteUrl;
                deleteTitle.textContent = action.dataset.threadTitle || "this conversation";
                renameForm.hidden = true;
                deleteForm.hidden = false;
            }
            backdrop.hidden = false;
            document.body.classList.add("thread-dialog-open");
            window.requestAnimationFrame(() => {
                if (mode === "rename") {
                    renameInput.focus();
                    renameInput.select();
                } else {
                    deleteForm.querySelector("[data-dialog-cancel]")?.focus();
                }
            });
        };

        const closeDialog = () => {
            if (!backdrop || backdrop.hidden) return;
            backdrop.hidden = true;
            document.body.classList.remove("thread-dialog-open");
            if (dialogReturnFocus?.isConnected) dialogReturnFocus.focus();
            dialogReturnFocus = null;
        };

        document.addEventListener("click", event => {
            const trigger = event.target.closest?.(".thread-menu-trigger");
            if (trigger) {
                event.preventDefault();
                const wrap = trigger.closest(".thread-menu-wrap");
                const menu = wrap?.querySelector(".thread-menu");
                if (!menu) return;
                if (activeMenu === menu) {
                    closeMenu(false);
                    return;
                }
                closeMenu(false);
                activeMenu = menu;
                menu.hidden = false;
                trigger.setAttribute("aria-expanded", "true");
                return;
            }

            const renameAction = event.target.closest?.(".thread-menu [data-rename-url]");
            if (renameAction) {
                event.preventDefault();
                openDialog("rename", renameAction);
                return;
            }
            const deleteAction = event.target.closest?.(".thread-menu [data-delete-url]");
            if (deleteAction) {
                event.preventDefault();
                openDialog("delete", deleteAction);
                return;
            }

            if (activeMenu && !activeMenu.closest(".thread-menu-wrap")?.contains(event.target)) {
                closeMenu(false);
            }
            if (backdrop && event.target === backdrop) closeDialog();
            if (event.target.closest?.("[data-dialog-cancel]")) closeDialog();
        });

        document.addEventListener("keydown", event => {
            if (backdrop && !backdrop.hidden) {
                if (event.key === "Escape") {
                    event.preventDefault();
                    closeDialog();
                    return;
                }
                if (event.key === "Tab") {
                    const focusable = Array.from(dialog.querySelectorAll(
                        'button:not([disabled]):not([hidden]), input:not([disabled]):not([hidden])'
                    )).filter(element => element.getClientRects().length);
                    if (!focusable.length) {
                        event.preventDefault();
                        dialog.focus();
                        return;
                    }
                    const first = focusable[0], last = focusable[focusable.length - 1];
                    if (event.shiftKey && document.activeElement === first) {
                        event.preventDefault(); last.focus();
                    } else if (!event.shiftKey && document.activeElement === last) {
                        event.preventDefault(); first.focus();
                    }
                }
                return;
            }
            if (event.key === "Escape" && activeMenu) {
                event.preventDefault(); closeMenu(true);
            } else if (activeMenu && (event.key === "ArrowDown" || event.key === "ArrowUp")) {
                const items = menuItems(activeMenu);
                if (!items.length) return;
                event.preventDefault();
                const current = items.indexOf(document.activeElement);
                const direction = event.key === "ArrowDown" ? 1 : -1;
                items[(current + direction + items.length) % items.length].focus();
            }
        });
    }

    document.addEventListener("DOMContentLoaded", () => {
        document.querySelectorAll("[data-toast]").forEach(initialiseToast);
        initialiseThreadManagement();
    });
})();