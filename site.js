(() => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // A restrained dotted cursor trail, using the site's teal accent.
  const finePointer = window.matchMedia("(pointer: fine)").matches;
  if (!reduceMotion && finePointer) {
    const cursorCanvas = document.createElement("canvas");
    cursorCanvas.className = "cursor-trail";
    cursorCanvas.setAttribute("aria-hidden", "true");
    document.body.appendChild(cursorCanvas);
    const ctx = cursorCanvas.getContext("2d");
    if (ctx) {
      const points = [];
      const pointCount = 10;
      let pointer = null;
      let frame = 0;
      let width = 0;
      let height = 0;
      let dpr = 1;
      let lastMove = 0;

      const resizeCursorCanvas = () => {
        dpr = Math.min(window.devicePixelRatio || 1, 2);
        width = window.innerWidth;
        height = window.innerHeight;
        cursorCanvas.width = Math.round(width * dpr);
        cursorCanvas.height = Math.round(height * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      };
      const animateCursor = () => {
        ctx.clearRect(0, 0, width, height);
        if (pointer) {
          points[0] = { x: pointer.x, y: pointer.y };
          for (let i = 1; i < points.length; i++) {
            const previous = points[i - 1];
            const current = points[i];
            current.x += (previous.x - current.x) * 0.34;
            current.y += (previous.y - current.y) * 0.34;
          }
          const idle = Math.min((performance.now() - lastMove) / 650, 1);
          const fade = 1 - idle;
          points.forEach((point, index) => {
            const progress = 1 - index / pointCount;
            const radius = 1.45 * progress + 0.35;
            ctx.beginPath();
            ctx.arc(point.x, point.y, radius, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(142, 201, 200, ${0.25 * progress * fade})`;
            ctx.fill();
          });
        }
        frame = requestAnimationFrame(animateCursor);
      };
      window.addEventListener("resize", resizeCursorCanvas, { passive: true });
      window.addEventListener("pointermove", (event) => {
        if (event.pointerType === "touch") return;
        if (!points.length) {
          for (let i = 0; i < pointCount; i++) {
            points.push({ x: event.clientX, y: event.clientY });
          }
        }
        pointer = { x: event.clientX, y: event.clientY };
        lastMove = performance.now();
      }, { passive: true });
      document.addEventListener("pointerleave", () => { pointer = null; });
      resizeCursorCanvas();
      frame = requestAnimationFrame(animateCursor);
      window.addEventListener("pagehide", () => {
        cancelAnimationFrame(frame);
        cursorCanvas.remove();
      }, { once: true });
    } else {
      cursorCanvas.remove();
    }
  }

  const experienceData = {
    atlantico: {
      title: "Instituto Atlântico",
      role: "Senior Product Designer",
      paragraphs: [
        "No Instituto Atlântico, desenho ferramentas internas para um cliente internacional de tecnologia. Transformo requisitos em fluxos, wireframes e protótipos, avalio a usabilidade e acompanho testes com usuários. Trabalho com engenharia para discutir a viabilidade das soluções e revisar os componentes de interface.",
        "Também trabalho com sistemas de design, QA visual e IA aplicada ao processo de design. De dezembro de 2022 a abril de 2023, atuei como Product Owner em um projeto da Dell Digital, alinhando prioridades com stakeholders e organizando o backlog com a equipe."
      ]
    },
    adplist: {
      title: "ADPList",
      role: "Mentor em UX Design",
      paragraphs: ["Mentoria para designers e profissionais em transição de carreira, com conversas sobre UX, portfólio e desenvolvimento profissional."]
    },
    dragao: {
      title: "Instituto Dragão do Mar",
      role: "Designer Sênior",
      paragraphs: []
    },
    ucb: {
      title: "União de Ciclistas do Brasil",
      role: "Designer voluntário",
      paragraphs: []
    }
  };

  const talkData = {
    kuya: { title: "Sobre [Viver] de Design no Ceará", meta: "25 SET 2026 · KUYA", image: "/assets/debate-sobre-viver-de-design-kuya.webp", alt: "Daniel Neves participa do debate Sobre [Viver] de Design no Ceará, na KUYA." },
    ninna: { title: "A Relação entre Design e Produto", meta: "29 SET 2026 · NINNA HUB", image: "/assets/fishbowl-design-e-produto-ninna-hub.webp", alt: "Daniel Neves participa do Fishbowl sobre design e produto no Ninna Hub." },
    unifor: { title: "O Design que Ninguém Vê", meta: "04 NOV 2026 · UNIFOR", image: "/assets/oficina-o-design-que-ninguem-ve-unifor.webp", alt: "Registro da oficina O Design que Ninguém Vê, realizada na Unifor." },
    unifanor: { title: "UX, IA e Tecnologia", meta: "06 NOV 2026 · UNIFANOR", image: "", alt: "" }
  };

  function renderExperience(button, pinned = false) {
    const data = experienceData[button.dataset.experience];
    if (!data) return;
    document.querySelectorAll(".experience-item").forEach((item) => {
      const active = item === button;
      item.classList.toggle("is-active", active);
      item.setAttribute("aria-pressed", String(active && pinned));
    });
    const title = document.getElementById("experience-detail-title");
    const role = document.getElementById("experience-detail-role");
    const copy = document.getElementById("experience-detail-copy");
    if (!title || !role || !copy) return;
    title.textContent = data.title;
    role.textContent = data.role;
    copy.replaceChildren(...data.paragraphs.map((paragraph) => {
      const p = document.createElement("p");
      p.textContent = paragraph;
      return p;
    }));
  }

  function renderTalk(button, pinned = false) {
    const data = talkData[button.dataset.talk];
    if (!data) return;
    document.querySelectorAll(".talk-item").forEach((item) => {
      const active = item === button;
      item.classList.toggle("is-active", active);
      item.setAttribute("aria-pressed", String(active && pinned));
    });
    const title = document.getElementById("talk-preview-title");
    const meta = document.getElementById("talk-preview-meta");
    const image = document.getElementById("talk-preview-image");
    if (title) title.textContent = data.title;
    if (meta) meta.textContent = data.meta;
    if (image) {
      if (data.image) {
        image.src = data.image;
        image.alt = data.alt;
        image.hidden = false;
      } else {
        image.removeAttribute("src");
        image.alt = "";
        image.hidden = true;
      }
    }
  }

  const experienceList = document.querySelector(".experience-list");
  const talkList = document.querySelector(".talk-list");
  const defaultExperience = document.querySelector('.experience-item[data-experience="atlantico"]');
  const defaultTalk = document.querySelector('.talk-item[data-talk="kuya"]');
  let pinnedExperience = false;
  let pinnedTalk = false;

  document.querySelectorAll(".experience-item").forEach((button) => {
    button.addEventListener("pointerenter", () => {
      if (!pinnedExperience) renderExperience(button);
    });
    button.addEventListener("focus", () => {
      if (!pinnedExperience) renderExperience(button);
    });
    button.addEventListener("click", () => {
      pinnedExperience = true;
      renderExperience(button, true);
    });
  });

  document.querySelectorAll(".talk-item").forEach((button) => {
    button.addEventListener("pointerenter", () => {
      if (!pinnedTalk) renderTalk(button);
    });
    button.addEventListener("focus", () => {
      if (!pinnedTalk) renderTalk(button);
    });
    button.addEventListener("click", () => {
      pinnedTalk = true;
      renderTalk(button, true);
    });
  });

  // Leaving the whole list releases the click lock and restores its default item.
  experienceList?.addEventListener("pointerleave", () => {
    pinnedExperience = false;
    if (defaultExperience) renderExperience(defaultExperience);
  });
  talkList?.addEventListener("pointerleave", () => {
    pinnedTalk = false;
    if (defaultTalk) renderTalk(defaultTalk);
  });

  // Keyboard users get the same preview behavior; leaving the list releases the lock.
  experienceList?.addEventListener("focusout", (event) => {
    if (experienceList.contains(event.relatedTarget)) return;
    pinnedExperience = false;
    if (defaultExperience) renderExperience(defaultExperience);
  });
  talkList?.addEventListener("focusout", (event) => {
    if (talkList.contains(event.relatedTarget)) return;
    pinnedTalk = false;
    if (defaultTalk) renderTalk(defaultTalk);
  });

  const updateScrolledState = () => {
    document.body.classList.toggle("has-scrolled", window.scrollY > 48);
  };
  updateScrolledState();
  window.addEventListener("scroll", updateScrolledState, { passive: true });

  const menuButton = document.querySelector(".menu-toggle");
  const mobileNav = document.getElementById("mobile-nav");
  if (menuButton && mobileNav) {
    menuButton.addEventListener("click", () => {
      const expanded = menuButton.getAttribute("aria-expanded") === "true";
      menuButton.setAttribute("aria-expanded", String(!expanded));
      mobileNav.hidden = expanded;
      menuButton.textContent = expanded ? "Menu" : "Fechar";
    });
    mobileNav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        mobileNav.hidden = true;
        menuButton.setAttribute("aria-expanded", "false");
        menuButton.textContent = "Menu";
      });
    });
  }

  if (!reduceMotion && "IntersectionObserver" in window) {
    const revealTargets = document.querySelectorAll(
      ".hero-copy, .hero-aside, .section-heading, .experience-list, .experience-detail, .education-item, .talk-item, .talk-preview, .community-copy, .community-card, .destination-card"
    );
    revealTargets.forEach((element, index) => {
      element.classList.add("js-reveal");
      element.style.transitionDelay = `${Math.min(index % 4, 3) * 55}ms`;
    });
    const observer = new IntersectionObserver((entries, currentObserver) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-visible");
        currentObserver.unobserve(entry.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -35px 0px" });
    revealTargets.forEach((element) => observer.observe(element));
  }

  document.querySelectorAll('a[href^="#"]').forEach((link) => {
    link.addEventListener("click", (event) => {
      const target = document.querySelector(link.getAttribute("href"));
      if (!target) return;
      event.preventDefault();
      target.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
      history.replaceState(null, "", link.getAttribute("href"));
    });
  });
})();
