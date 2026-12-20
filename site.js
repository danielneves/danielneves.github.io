(() => {
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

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
    kuya: { title: "Sobre [Viver] de Design no Ceará", meta: "25 SET 2026 · KUYA", image: "/assets/sobre-viver-de-design-kuya.webp", alt: "Daniel Neves participa do debate Sobre Viver de Design no Ceará, no KUYA — Centro de Design do Ceará." },
    ninna: { title: "A Relação entre Design e Produto", meta: "29 SET 2026 · NINNA HUB", image: "/assets/fishbowl-design-e-produto-ninna-hub.webp", alt: "Daniel Neves participa de um Fishbowl sobre a relação entre Design e Produto no Ninna Hub." },
    unifor: { title: "O Design que Ninguém Vê", meta: "04 NOV 2026 · UNIFOR", image: "/assets/oficina-o-design-que-ninguem-ve-unifor.webp", alt: "Daniel Neves com participantes da oficina O Design que Ninguém Vê, na Unifor." },
    unifanor: { title: "UX, IA e Tecnologia", meta: "06 NOV 2026 · UNIFANOR" },
    videocast: { title: "Participação em videocast", meta: "VIDEOCAST", image: "/assets/videocast-design-estudio.webp", alt: "Daniel Neves participa de um videocast em estúdio, sentado à mesa com duas apresentadoras e microfones." }
  };

  function selectExperience(button) {
    const data = experienceData[button.dataset.experience];
    if (!data) return;
    document.querySelectorAll(".experience-item").forEach((item) => {
      const active = item === button;
      item.classList.toggle("is-active", active);
      item.setAttribute("aria-pressed", String(active));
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
    const panel = document.querySelector(".experience-detail");
    if (panel) {
      panel.style.animation = "none";
      void panel.offsetWidth;
      panel.style.animation = "";
    }
  }

  function selectTalk(button) {
    const data = talkData[button.dataset.talk];
    if (!data) return;
    document.querySelectorAll(".talk-item").forEach((item) => {
      const active = item === button;
      item.classList.toggle("is-active", active);
      item.setAttribute("aria-pressed", String(active));
    });
    const title = document.getElementById("talk-preview-title");
    const meta = document.getElementById("talk-preview-meta");
    const image = document.getElementById("talk-preview-image");
    if (title) title.textContent = data.title;
    if (meta) meta.textContent = data.meta;
    if (image && data.image) {
      image.src = data.image;
      image.alt = data.alt || data.title;
      image.hidden = false;
    } else if (image) {
      image.hidden = true;
      image.removeAttribute("src");
      image.alt = "";
    }
  }

  document.querySelectorAll(".experience-item").forEach((button) => {
    button.addEventListener("click", () => selectExperience(button));
    button.addEventListener("focus", () => selectExperience(button));
  });
  document.querySelectorAll(".talk-item").forEach((button) => {
    button.addEventListener("click", () => selectTalk(button));
    button.addEventListener("focus", () => selectTalk(button));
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
