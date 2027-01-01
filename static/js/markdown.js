(() => {
    "use strict";

    const escapeHTML = value => String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[character]);

    function renderInline(source) {
        let text = escapeHTML(source);
        const code = [];
        text = text.replace(/`([^`]+)`/g, (_, value) => {
            const token = `@@INLINE_CODE_${code.length}@@`;
            code.push(`<code>${value}</code>`);
            return token;
        });
        text = text.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g,
            '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
        text = text.replace(/\*\*(.+?)\*\*|__(.+?)__/g, "<strong>$1$2</strong>");
        text = text.replace(/~~(.+?)~~/g, "<del>$1</del>");
        text = text.replace(/\*(?!\s)(.+?)(?<!\s)\*|_(?!\s)(.+?)(?<!\s)_/g, "<em>$1$2</em>");
        return text.replace(/@@INLINE_CODE_(\d+)@@/g, (_, index) => code[Number(index)]);
    }

    function renderMarkdown(markdown) {
        const source = String(markdown || "")
            .replace(/^\*([^*\n]+)\*\*:/gm, "**$1**:")
            .replace(/\r\n?/g, "\n");
        const lines = source.split("\n");
        const output = [];
        let paragraph = [];
        const flushParagraph = () => {
            if (paragraph.length) {
                output.push(`<p>${renderInline(paragraph.join(" "))}</p>`);
                paragraph = [];
            }
        };
        const isBlockStart = line =>
            /^\s*```/.test(line) || /^\s{0,3}#{1,6}\s/.test(line) ||
            /^\s{0,3}(?:[-*_]\s*){3,}$/.test(line) ||
            /^\s*>/.test(line) || /^\s*[-+*]\s+/.test(line) ||
            /^\s*\d+[.)]\s+/.test(line);

        for (let i = 0; i < lines.length; i += 1) {
            const line = lines[i];
            if (!line.trim()) { flushParagraph(); continue; }

            if (/^\s*```/.test(line)) {
                flushParagraph();
                const language = line.trim().slice(3).trim().split(/\s+/)[0];
                const code = [];
                i += 1;
                while (i < lines.length && !/^\s*```\s*$/.test(lines[i])) {
                    code.push(lines[i]);
                    i += 1;
                }
                const languageClass = /^[a-z0-9_-]+$/i.test(language) ? ` class="language-${language}"` : "";
                output.push(`<pre><code${languageClass}>${escapeHTML(code.join("\n"))}</code></pre>`);
                continue;
            }
            const heading = line.match(/^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$/);
            if (heading) {
                flushParagraph();
                const level = heading[1].length;
                output.push(`<h${level}>${renderInline(heading[2])}</h${level}>`);
                continue;
            }
            if (/^\s{0,3}(?:[-*_]\s*){3,}$/.test(line)) {
                flushParagraph(); output.push("<hr>"); continue;
            }
            if (/^\s*>/.test(line)) {
                flushParagraph();
                const quote = [];
                while (i < lines.length && /^\s*>/.test(lines[i])) {
                    quote.push(lines[i].replace(/^\s*>\s?/, ""));
                    i += 1;
                }
                i -= 1;
                output.push(`<blockquote>${renderMarkdown(quote.join("\n"))}</blockquote>`);
                continue;
            }
            const unordered = line.match(/^\s*[-+*]\s+(.+)$/);
            const ordered = line.match(/^\s*\d+[.)]\s+(.+)$/);
            if (unordered || ordered) {
                flushParagraph();
                const isOrdered = Boolean(ordered);
                const items = [];
                while (i < lines.length) {
                    const match = lines[i].match(isOrdered
                        ? /^\s*\d+[.)]\s+(.+)$/ : /^\s*[-+*]\s+(.+)$/);
                    if (!match) break;
                    items.push(`<li>${renderInline(match[1])}</li>`);
                    i += 1;
                }
                i -= 1;
                output.push(`<${isOrdered ? "ol" : "ul"}>${items.join("")}</${isOrdered ? "ol" : "ul"}>`);
                continue;
            }
            if (isBlockStart(line)) { flushParagraph(); }
            paragraph.push(line.trim());
        }
        flushParagraph();
        return output.join("");
    }

    function createTypingIndicator(label = "AI is typing") {
        const indicator = document.createElement("div");
        indicator.className = "chat-typing";
        indicator.setAttribute("role", "status");
        indicator.setAttribute("aria-label", label);
        indicator.innerHTML = '<span></span><span></span><span></span>';
        return indicator;
    }

    window.DoItNowChatUI = { renderMarkdown, createTypingIndicator };
})();
