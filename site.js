(() => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // Dotted cursor field: a soft teal glow that follows the pointer with a fluid tail.
  const finePointer = window.matchMedia("(pointer: fine)").matches;
  if (!reduceMotion && finePointer) {
    const cursorCanvas = document.createElement("canvas");
    cursorCanvas.className = "cursor-trail";
    cursorCanvas.setAttribute("aria-hidden", "true");
    document.body.appendChild(cursorCanvas);
    const ctx = cursorCanvas.getContext("2d");
    if (ctx) {
      const points = [];
      const pointCount = 18;
      const spacing = 30;
      let pointer = null;
      let frame = 0;
      let width = 0;
      let height = 0;
      let dpr = 1;
      let lastMove = 0;
      let presence = 0;

      const resizeCursorCanvas = () => {
        dpr = Math.min(window.devicePixelRatio || 1, 1.75);
        width = window.innerWidth;
        height = window.innerHeight;
        cursorCanvas.width = Math.round(width * dpr);
        cursorCanvas.height = Math.round(height * dpr);
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      };

      const segmentDistance = (x, y, a, b) => {
        const dx = b.x - a.x;
        const dy = b.y - a.y;
        const length = dx * dx + dy * dy;
        const t = length ? Math.max(0, Math.min(1, ((x - a.x) * dx + (y - a.y) * dy) / length)) : 0;
        return Math.hypot(x - (a.x + dx * t), y - (a.y + dy * t));
      };

      const animateCursor = () => {
        ctx.clearRect(0, 0, width, height);
        const now = performance.now();
        const idle = pointer ? Math.max(0, now - lastMove - 120) : 1200;
        const idleFade = Math.max(0, 1 - idle / 1050);
        const target = pointer ? idleFade : 0;
        presence += (target - presence) * 0.075;

        if (points.length && presence > 0.008) {
          points[0].x += (pointer.x - points[0].x) * 0.24;
          points[0].y += (pointer.y - points[0].y) * 0.24;
          for (let i = 1; i < points.length; i++) {
            points[i].x += (points[i - 1].x - points[i].x) * 0.42;
            points[i].y += (points[i - 1].y - points[i].y) * 0.42;
          }

          const activePoints = points.slice(0, pointCount);
          const minX = Math.max(0, Math.min(...activePoints.map(p => p.x)) - 190);
          const maxX = Math.min(width, Math.max(...activePoints.map(p => p.x)) + 190);
          const minY = Math.max(0, Math.min(...activePoints.map(p => p.y)) - 190);
          const maxY = Math.min(height, Math.max(...activePoints.map(p => p.y)) + 190);

          // Broad, low-contrast bloom around the head and the moving tail.
          activePoints.forEach((point, index) => {
            const strength = 1 - index / pointCount;
            const radius = 155 * strength + 28;
            const glow = ctx.createRadialGradient(point.x, point.y, 0, point.x, point.y, radius);
            glow.addColorStop(0, `rgba(142, 201, 200, ${0.105 * strength * presence})`);
            glow.addColorStop(0.48, `rgba(142, 201, 200, ${0.045 * strength * presence})`);
            glow.addColorStop(1, "rgba(142, 201, 200, 0)");
            ctx.fillStyle = glow;
            ctx.fillRect(point.x - radius, point.y - radius, radius * 2, radius * 2);
          });

          // Dots brighten near the trail, creating the dotted-field effect.
          const startX = Math.floor(minX / spacing) * spacing;
          const startY = Math.floor(minY / spacing) * spacing;
          for (let x = startX; x <= maxX; x += spacing) {
            for (let y = startY; y <= maxY; y += spacing) {
              let nearest = Infinity;
              let segmentIndex = 0;
              for (let i = 0; i < activePoints.length - 1; i++) {
                const distance = segmentDistance(x, y, activePoints[i], activePoints[i + 1]);
                if (distance < nearest) {
                  nearest = distance;
                  segmentIndex = i;
                }
              }
              const headDistance = Math.hypot(x - activePoints[0].x, y - activePoints[0].y);
              nearest = Math.min(nearest, headDistance * 0.92);
              const influence = Math.max(0, 1 - nearest / 175);
              if (influence < 0.025) continue;
              const recency = 1 - segmentIndex / pointCount;
              const alpha = Math.min(0.68, (0.08 + influence * influence * 0.5) * (0.35 + recency * 0.65) * presence);
              const radius = 1.1 + influence * 1.7;
              ctx.beginPath();
              ctx.arc(x, y, radius, 0, Math.PI * 2);
              ctx.fillStyle = `rgba(167, 216, 213, ${alpha})`;
              ctx.fill();
            }
          });

          // A soft, continuous ribbon ties the dots together without becoming a cursor blob.
          ctx.beginPath();
          ctx.moveTo(activePoints[0].x, activePoints[0].y);
          for (let i = 1; i < activePoints.length - 1; i++) {
            const midX = (activePoints[i].x + activePoints[i + 1].x) / 2;
            const midY = (activePoints[i].y + activePoints[i + 1].y) / 2;
            ctx.quadraticCurveTo(activePoints[i].x, activePoints[i].y, midX, midY);
          }
          ctx.strokeStyle = `rgba(142, 201, 200, ${0.12 * presence})`;
          ctx.lineWidth = 22;
          ctx.lineCap = "round";
          ctx.lineJoin = "round";
          ctx.shadowColor = `rgba(142, 201, 200, ${0.22 * presence})`;
          ctx.shadowBlur = 28;
          ctx.stroke();
          ctx.shadowBlur = 0;
        }

        frame = requestAnimationFrame(animateCursor);
      };

      window.addEventListener("resize", resizeCursorCanvas, { passive: true });
      window.addEventListener("pointermove", (event) => {
        if (event.pointerType === "touch") return;
        if (!points.length) {
          for (let i = 0; i < pointCount; i++) points.push({ x: event.clientX, y: event.clientY });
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
    button.addEventListener("pointerenter", (event) => {
      if (event.pointerType === "mouse" && !pinnedExperience) renderExperience(button);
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
    button.addEventListener("pointerenter", (event) => {
      if (event.pointerType === "mouse" && !pinnedTalk) renderTalk(button);
    });
    button.addEventListener("focus", () => {
      if (!pinnedTalk) renderTalk(button);
    });
    button.addEventListener("click", () => {
      pinnedTalk = true;
      renderTalk(button, true);
    });
  });

  // Only mouse hover releases a pinned preview; touch users keep their selection.
  experienceList?.addEventListener("pointerleave", (event) => {
    if (event.pointerType !== "mouse") return;
    pinnedExperience = false;
    if (defaultExperience) renderExperience(defaultExperience);
  });
  talkList?.addEventListener("pointerleave", (event) => {
    if (event.pointerType !== "mouse") return;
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
    const closeMobileNav = () => {
      mobileNav.hidden = true;
      menuButton.setAttribute("aria-expanded", "false");
      menuButton.textContent = "Menu";
    };
    menuButton.addEventListener("click", () => {
      const shouldOpen = menuButton.getAttribute("aria-expanded") !== "true";
      mobileNav.hidden = !shouldOpen;
      menuButton.setAttribute("aria-expanded", String(shouldOpen));
      menuButton.textContent = shouldOpen ? "Fechar" : "Menu";
    });
    mobileNav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", closeMobileNav);
    });
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && menuButton.getAttribute("aria-expanded") === "true") {
        closeMobileNav();
        menuButton.focus();
      }
    });
    document.addEventListener("click", (event) => {
      if (
        menuButton.getAttribute("aria-expanded") === "true" &&
        !mobileNav.contains(event.target) &&
        !menuButton.contains(event.target)
      ) closeMobileNav();
    });
    window.matchMedia("(min-width: 641px)").addEventListener("change", closeMobileNav);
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
