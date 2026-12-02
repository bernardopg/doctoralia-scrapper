// Doctoralia Scrapper site: theme toggle, search, copy buttons, tabs and
// the documentation table of contents. No dependencies.
(() => {
  "use strict";

  const script = document.currentScript;
  const root = (script && script.dataset.root) || "./";
  const html = document.documentElement;

  // Theme
  const toggle = document.querySelector("[data-theme-toggle]");
  if (toggle) {
    toggle.addEventListener("click", () => {
      const dark = html.dataset.theme
        ? html.dataset.theme === "dark"
        : window.matchMedia("(prefers-color-scheme: dark)").matches;
      html.dataset.theme = dark ? "light" : "dark";
      try {
        localStorage.setItem("ds-theme", html.dataset.theme);
      } catch (error) {
        // Storage can be blocked; the choice then lasts for this page only.
      }
    });
  }

  // Copy buttons
  const copyText = async (text, button) => {
    try {
      await navigator.clipboard.writeText(text);
      const label = button.textContent;
      button.textContent = "Copiado";
      setTimeout(() => {
        button.textContent = label;
      }, 1600);
    } catch (error) {
      button.textContent = "Selecione e copie";
    }
  };
  document.querySelectorAll("[data-copy]").forEach((button) => {
    button.addEventListener("click", () => copyText(button.dataset.copy, button));
  });
  document.querySelectorAll(".prose pre.code").forEach((block) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "copy";
    button.textContent = "Copiar";
    button.addEventListener("click", () => {
      copyText(block.querySelector("code").textContent, button);
    });
    block.append(button);
  });

  // Tabs
  document.querySelectorAll("[data-tabs]").forEach((group) => {
    const tabs = [...group.querySelectorAll('[role="tab"]')];
    const select = (tab) => {
      tabs.forEach((other) => {
        const active = other === tab;
        other.setAttribute("aria-selected", String(active));
        other.tabIndex = active ? 0 : -1;
        document.getElementById(other.getAttribute("aria-controls")).hidden = !active;
      });
    };
    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => select(tab));
      tab.addEventListener("keydown", (event) => {
        if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
        const step = event.key === "ArrowRight" ? 1 : -1;
        const next = tabs[(index + step + tabs.length) % tabs.length];
        select(next);
        next.focus();
      });
    });
  });

  // Documentation menu on small screens
  const navToggle = document.querySelector("[data-nav-toggle]");
  const nav = document.querySelector("[data-nav]");
  if (navToggle && nav) {
    navToggle.addEventListener("click", () => {
      const open = nav.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(open));
    });
  }

  // Heading anchors and the active entry of "Nesta página"
  document.querySelectorAll(".prose h2[id], .prose h3[id]").forEach((heading) => {
    const anchor = document.createElement("a");
    anchor.className = "heading-anchor";
    anchor.href = `#${encodeURIComponent(heading.id)}`;
    anchor.setAttribute("aria-label", `Link para a seção ${heading.textContent}`);
    anchor.textContent = "#";
    heading.append(anchor);
  });
  const tocLinks = new Map();
  document.querySelectorAll(".toc a").forEach((link) => {
    tocLinks.set(decodeURIComponent(link.hash.slice(1)), link);
  });
  if (tocLinks.size && "IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          tocLinks.forEach((link) => link.classList.remove("active"));
          const link = tocLinks.get(entry.target.id);
          if (link) link.classList.add("active");
        });
      },
      { rootMargin: "-80px 0px -70% 0px" },
    );
    document.querySelectorAll(".prose h2[id], .prose h3[id]").forEach((heading) => {
      observer.observe(heading);
    });
  }

  // Reveal on scroll
  const revealed = document.querySelectorAll(".reveal");
  if (revealed.length && "IntersectionObserver" in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add("in");
          observer.unobserve(entry.target);
        });
      },
      { rootMargin: "0px 0px -8% 0px" },
    );
    revealed.forEach((element) => observer.observe(element));
  } else {
    revealed.forEach((element) => element.classList.add("in"));
  }

  // Search
  const dialog = document.querySelector("[data-search]");
  const input = document.querySelector("[data-search-input]");
  const results = document.querySelector("[data-search-results]");
  const empty = document.querySelector("[data-search-empty]");
  if (!dialog || !input || !results || !dialog.showModal) return;

  let index = null;
  const normalize = (text) =>
    text
      .toLowerCase()
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "");
  const escapeHtml = (text) =>
    text.replace(/[&<>"]/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[char]);

  const load = async () => {
    if (index) return index;
    const response = await fetch(`${root}search-index.json`);
    const pages = await response.json();
    index = pages.map((page) => ({
      ...page,
      haystack: normalize(page.text),
      titleKey: normalize(page.title),
      headingKey: normalize(page.headings.join(" ")),
    }));
    return index;
  };

  const snippet = (page, term) => {
    const at = page.haystack.indexOf(term);
    if (at < 0) return escapeHtml(page.text.slice(0, 120));
    const start = Math.max(0, at - 50);
    const before = escapeHtml(page.text.slice(start, at));
    const match = escapeHtml(page.text.slice(at, at + term.length));
    const after = escapeHtml(page.text.slice(at + term.length, at + term.length + 80));
    return `${start > 0 ? "…" : ""}${before}<mark>${match}</mark>${after}`;
  };

  const render = async () => {
    const terms = normalize(input.value).split(/\s+/).filter(Boolean);
    if (!terms.length) {
      results.replaceChildren();
      empty.hidden = true;
      return;
    }
    const pages = await load();
    const scored = [];
    pages.forEach((page) => {
      let score = 0;
      for (const term of terms) {
        const inTitle = page.titleKey.includes(term);
        const inHeading = page.headingKey.includes(term);
        const inText = page.haystack.includes(term);
        if (!inTitle && !inHeading && !inText) return;
        score += (inTitle ? 10 : 0) + (inHeading ? 4 : 0) + (inText ? 1 : 0);
      }
      scored.push({ page, score });
    });
    scored.sort((a, b) => b.score - a.score);
    results.innerHTML = scored
      .slice(0, 12)
      .map(
        ({ page }) =>
          `<li><a href="${root}${encodeURI(page.url)}"><strong>${escapeHtml(page.title)}</strong>` +
          `<span>${snippet(page, terms[0])}</span></a></li>`,
      )
      .join("");
    empty.hidden = scored.length > 0;
  };

  const open = () => {
    if (dialog.open) return;
    dialog.showModal();
    input.select();
    load().catch(() => {});
  };
  document.querySelectorAll("[data-search-open]").forEach((button) => {
    button.addEventListener("click", open);
  });
  document.addEventListener("keydown", (event) => {
    const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(event.target.tagName) || event.target.isContentEditable;
    if ((event.key === "/" && !typing) || (event.key.toLowerCase() === "k" && (event.ctrlKey || event.metaKey))) {
      event.preventDefault();
      open();
    }
  });
  input.addEventListener("input", () => {
    render().catch(() => {
      empty.hidden = false;
    });
  });
  input.addEventListener("keydown", (event) => {
    if (event.key !== "ArrowDown" && event.key !== "Enter") return;
    // Enter opens the best match instead of submitting (closing) the dialog.
    event.preventDefault();
    const first = results.querySelector("a");
    if (!first) return;
    if (event.key === "Enter") first.click();
    else first.focus();
  });
  results.addEventListener("keydown", (event) => {
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    event.preventDefault();
    const links = [...results.querySelectorAll("a")];
    const at = links.indexOf(document.activeElement);
    const next = event.key === "ArrowDown" ? links[at + 1] : links[at - 1] || input;
    if (next) next.focus();
  });
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
})();
