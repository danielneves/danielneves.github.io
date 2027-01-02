(() => {
  const entries = [
    {
      id: "manual-ocarina-of-time-2026",
      title: "The Legend of Zelda: Ocarina of Time",
      category: "Games",
      platform: "Nintendo Switch 2",
      year: 2026,
      date: "2026.12.12",
      rating: 5,
      comment: "",
      source: "ARQUIVO PESSOAL · REGISTRO MANUAL",
      mark: "Z",
      coverImage: "./assets/covers/ocarina-of-time-switch2-poster.webp",
      url: "https://www.nintendo.com/us/store/products/the-legend-of-zelda-ocarina-of-time-125697/"
    },
    {
      id: "manual-gta-vi-2026",
      title: "Grand Theft Auto VI",
      category: "Games",
      platform: "PlayStation 5",
      year: 2026,
      date: "2026.12.20",
      comment: "",
      source: "ARQUIVO PESSOAL · JOGANDO",
      gameStatus: "Jogando",
      coverImage: "./assets/covers/grand-theft-auto-vi-ps5.jpg",
      url: "https://www.rockstargames.com/VI"
    },
    {
      id: "manual-metaphor-refantazio-2026",
      title: "Metaphor: ReFantazio",
      category: "Games",
      platform: "Nintendo Switch 2",
      year: 2026,
      date: "2026.12.20",
      comment: "",
      source: "ARQUIVO PESSOAL · JOGANDO",
      gameStatus: "Jogando",
      coverImage: "./assets/covers/metaphor-refantazio-switch2.jpg"
    },
    {
      id: "manual-hades-ii-2026",
      title: "Hades II",
      category: "Games",
      platform: "Nintendo Switch 2",
      year: 2026,
      date: "2026.12.20",
      comment: "",
      source: "ARQUIVO PESSOAL · JOGANDO",
      gameStatus: "Jogando",
      coverImage: "./assets/covers/hades-ii-switch2.jpg",
      url: "https://www.supergiantgames.com/games/hades-ii/"
    },
    {
      id: "manual-twilight-princess-hd-2026",
      title: "The Legend of Zelda: Twilight Princess HD",
      category: "Games",
      platform: "Wii U",
      year: 2026,
      date: "2026.12.23",
      comment: "",
      source: "ARQUIVO PESSOAL · JOGANDO",
      gameStatus: "Jogando",
      mark: "Z"
    },
    {
      id: "manual-crime-no-copan-2026",
      title: "Crime no Copan",
      category: "Books",
      author: "Victor Bonini",
      year: 2026,
      date: "2026.12.19",
      comment: "",
      source: "ARQUIVO PESSOAL · LEITURA ATUAL",
      readingStatus: "Lendo",
      coverImage: "./assets/covers/crime-no-copan.jpg",
      url: "https://www.companhiadasletras.com.br/9788535946000-crime-no-copan/p"
    }
  ];
  // Asset files remain in /media/assets after the archive moved to /arquivo.
  function assetUrl(path) {
    if (!path) return "";
    const value = String(path);
    if (value.startsWith("http://") || value.startsWith("https://") || value.startsWith("/")) return value;
    const relative = value.startsWith("./") ? value.slice(2) : value;
    return "/media/" + (relative.startsWith("media/") ? relative.slice(6) : relative);
  }
  const categories = ["All", "Books", "Movies", "Games", "Series", "Music", "Other"];
  const categoryLabels = { All: "Tudo", Games: "Jogos", Movies: "Filmes", Series: "Séries", Books: "Livros", Music: "Música", Other: "Outros" };
  const monthFormatter = new Intl.DateTimeFormat("pt-BR", { month: "long" });
  const dateFormatter = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "short" });
  let years = [...new Set(entries.map(entry => entry.year))].sort((a,b) => b-a);
  let activeYear = years.includes(2026) ? 2026 : (years[0] || new Date().getFullYear());
  let monthOrder = "desc";

  async function loadLetterboxdCurrentYear(year) {
    const response = await fetch(`/media/letterboxd-${year}.json`);
    if (!response.ok) throw new Error(`Letterboxd ${year} JSON returned HTTP ${response.status}`);
    const rows = await response.json();
    if (!Array.isArray(rows)) throw new Error(`Letterboxd ${year} JSON has an unexpected format.`);

    for (const [slug, title, releaseYear, date, rating, comment, rewatch, url] of rows) {
      entries.push({
        id: `lb-${slug}-${date.replaceAll(".", "")}`,
        title,
        category: "Movies",
        year: Number(date.slice(0, 4)),
        releaseYear,
        date,
        rating,
        comment: comment || "",
        source: comment ? "RESENHA PESSOAL · LETTERBOXD" : "DIÁRIO · LETTERBOXD",
        rewatch: Boolean(rewatch),
        url: url || `https://boxd.it/${slug}`
      });
    }
    entries.sort((left, right) => right.date.localeCompare(left.date));
  }

  async function loadLetterboxd2025() {
    const response = await fetch("/media/letterboxd-2025.json");
    if (!response.ok) throw new Error("Could not load the 2025 Letterboxd archive.");
    const archive = await response.json();
    for (const item of archive.entries || []) {
      const slug = item.url.split("/").pop();
      entries.push({
        id: `lb-${slug}-${item.watched_at.replaceAll("-", "")}`,
        title: item.title,
        category: "Movies",
        year: Number(item.watched_at.slice(0, 4)),
        releaseYear: item.release_year,
        date: item.watched_at.replaceAll("-", "."),
        rating: item.rating,
        comment: "",
        source: "DIÁRIO · LETTERBOXD",
        rewatch: Boolean(item.rewatch),
        tags: item.tags || [],
        url: item.url
      });
    }
    entries.sort((left, right) => right.date.localeCompare(left.date));
  }


  async function loadLetterboxdYear(year) {
    const response = await fetch(`/media/letterboxd-${year}.json`);
    if (!response.ok) throw new Error(`Could not load the ${year} Letterboxd archive.`);
    const archive = await response.json();

    if (Array.isArray(archive)) {
      for (const [slug, title, releaseYear, watchedAt, rating, comment, rewatch, url] of archive) {
        entries.push({
          id: `lb-${slug}-${watchedAt.replaceAll(".", "")}`,
          title,
          category: "Movies",
          year: Number(watchedAt.slice(0, 4)),
          releaseYear,
          date: watchedAt,
          rating,
          comment: comment || "",
          source: comment ? "RESENHA PESSOAL · LETTERBOXD" : "DIÁRIO · LETTERBOXD",
          rewatch: Boolean(rewatch),
          url: url || `https://boxd.it/${slug}`
        });
      }
    } else {
      for (const item of archive.entries || []) {
        const [watchedAt, loggedAt, title, releaseYear, rating, rewatch, tags, url] = Array.isArray(item)
          ? item
          : [item.watched_at, item.logged_at, item.title, item.release_year, item.rating, item.rewatch, item.tags, item.url];
        const slug = url.split("/").pop();
        entries.push({
          id: `lb-${slug}-${watchedAt.replaceAll("-", "")}`,
          title,
          category: "Movies",
          year: Number(watchedAt.slice(0, 4)),
          releaseYear,
          date: watchedAt.replaceAll("-", "."),
          loggedAt,
          rating,
          comment: "",
          source: "DIÁRIO · LETTERBOXD",
          rewatch: Boolean(rewatch),
          tags: tags || [],
          url
        });
      }
    }

    entries.sort((left, right) => right.date.localeCompare(left.date));
  }

  async function loadLetterboxdYearsBefore2020() {
    const response = await fetch("/media/letterboxd-2012-2019.json");
    if (!response.ok) throw new Error(`Letterboxd 2012–2019 JSON returned HTTP ${response.status}`);
    const archive = await response.json();
    if (!Array.isArray(archive.archives)) throw new Error("Pre-2020 Letterboxd archive has an unexpected format.");

    for (const yearArchive of archive.archives) {
      for (const [watchedAt, loggedAt, title, releaseYear, rating, rewatch, tags, url] of yearArchive.entries || []) {
        const slug = url.split("/").pop();
        entries.push({
          id: `lb-${slug}-${watchedAt.replaceAll("-", "")}`,
          title,
          category: "Movies",
          year: Number(watchedAt.slice(0, 4)),
          releaseYear,
          date: watchedAt.replaceAll("-", "."),
          loggedAt,
          rating,
          comment: "",
          source: "DIÁRIO · LETTERBOXD",
          rewatch: Boolean(rewatch),
          tags: tags || [],
          url
        });
      }
    }
    entries.sort((left, right) => right.date.localeCompare(left.date));
  }

  function normalizedMovieTitle(value) {
    return String(value || "")
      .normalize("NFKD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, " ")
      .trim();
  }

  async function loadMoviePosters() {
    const response = await fetch("/media/movie-posters.json");
    if (!response.ok) return;
    const manifest = await response.json();
    let updated = 0;
    for (const entry of entries) {
      if (entry.category !== "Movies" || !entry.releaseYear) continue;
      const key = normalizedMovieTitle(entry.title) + "|" + Number(entry.releaseYear || 0);
      const poster = manifest.posters?.[key];
      if (poster?.file) {
        entry.coverImage = poster.file;
        updated++;
      }
    }
    console.info(`TMDb textless movie artwork attached to ${updated} diary entries.`);
  }

  function updateHeroHighlights(lastfmIndex = null) {
    const latestFilm = entries
      .filter(entry => entry.category === "Movies" && Number(entry.rating) >= 4.5)
      .sort((a, b) => b.date.localeCompare(a.date))[0];
    const filmLink = $("hero-film");
    const filmFallback = $("hero-film-fallback");
    if (latestFilm) {
      filmLink.textContent = latestFilm.title;
      filmLink.href = latestFilm.url || "https://letterboxd.com/";
      filmLink.hidden = false;
      filmFallback.hidden = true;
    } else {
      filmLink.hidden = true;
      filmFallback.hidden = false;
    }

    const gameEntries = entries.filter(entry => entry.category === "Games" && entry.gameStatus === "Jogando");
    const gameNames = gameEntries.map(entry => {
      const title = escapeHtml(entry.title);
      if (!entry.platform) return title;
      const platform = escapeHtml(entry.platform);
      return `<span class="hero-game">${title}<span class="platform-info" tabindex="0" role="note" aria-label="Plataforma: ${platform}"><span aria-hidden="true">i</span><span class="platform-tooltip" role="tooltip">${platform}</span></span></span>`;
    });
    const heroGames = gameNames.length > 1
      ? `${gameNames.slice(0, -1).join(", ")} e ${gameNames[gameNames.length - 1]}`
      : (gameNames[0] || "novos jogos");
    $("hero-games").innerHTML = heroGames;

        const currentBook = entries.find(entry => entry.category === "Books" && entry.readingStatus === "Lendo");
    $("hero-reading").textContent = currentBook
      ? `${currentBook.title}, de ${currentBook.author}`
      : "atualmente";

    const artistSummary = lastfmIndex?.last_60d_artist;
    const topArtist = artistSummary?.complete ? artistSummary.name : null;
    $("hero-artist").textContent = topArtist || "histórico em formação";
    $("hero-artist").title = topArtist
      ? `Artista mais ouvido nos últimos 60 dias · ${artistSummary.play_count} reproduções`
      : "O histórico ainda não cobre os últimos 60 dias completos.";
  }

  let lastfmIndex = null;

  async function loadLastFm() {
    const indexResponse = await fetch("/media/lastfm/index.json");
    if (!indexResponse.ok) return;
    const index = await indexResponse.json();
    lastfmIndex = index;

    // Fetch monthly snapshots concurrently instead of waiting for each month.
    const snapshots = await Promise.all((index.months || []).map(async month => {
      try {
        const response = await fetch("/media/lastfm/" + month.file);
        if (!response.ok) return null;
        return await response.json();
      } catch (error) {
        console.warn("[media] Last.fm month could not be loaded:", month.file, error);
        return null;
      }
    }));

    for (const snapshot of snapshots.filter(Boolean)) {
      for (const album of (snapshot.albums || []).slice(0, 3)) {
        entries.push({
          id: "lastfm-" + snapshot.year + "-" + snapshot.month + "-" + album.rank + "-" + album.artist + "-" + album.name,
          title: album.name, artist: album.artist, category: "Music", year: snapshot.year,
          date: snapshot.year + "." + String(snapshot.month).padStart(2, "0") + ".01",
          playCount: album.play_count, rank: album.rank, isNewDiscovery: album.is_new_discovery,
          source: "LAST.FM · ARQUIVO MENSAL", coverImage: album.image || "",
          url: album.url || "https://www.last.fm/user/danielnbl"
        });
      }
    }
    entries.sort((left, right) => right.date.localeCompare(left.date));
  }

  let activeCategory = "All";
  let lastFocused = null;
  let revealObserver = null;
  let renderTimer = null;
  let drawerCloseTimer = null;

  const $ = id => document.getElementById(id);
  const yearTrack = $("year-track");
  const monthOrderToggle = $("month-order-toggle");
  const list = $("archive-list");
  const empty = $("empty-state");
  const backdrop = $("drawer-backdrop");
  const drawer = $("comment-drawer");

  const escapeHtml = value => String(value).replace(/[&<>"']/g, char => ({
    "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
  }[char]));

  function renderYears() {
    yearTrack.innerHTML = years.map(year =>
      '<button type="button" data-year="' + year + '" aria-current="' + (year === activeYear ? "true" : "false") + '">' + year + '</button>'
    ).join("");
  }

    function stars(rating) {
    if (!rating) return "";
    const value = Math.max(0, Math.min(5, Number(rating)));
    const full = Math.floor(value);
    const half = value - full >= 0.5;
    const emptyStars = 5 - full - (half ? 1 : 0);
    return "★".repeat(full) + (half ? "½" : "") +
      `<span class="empty-stars">${"★".repeat(emptyStars)}</span>`;
  }

  function musicPlaceholderMarkup() {
    const rows = Array.from({ length: 3 }, (_, index) => {
      const rank = String(index + 1).padStart(2, "0");
      return `
        <article class="media-row music-row album-placeholder" aria-hidden="true" style="--row-index:${index}">
          <div class="cover album-cover album-cover-placeholder"><span>${rank}</span></div>
          <div class="media-copy">
            <h4 class="media-title">Álbum aguardando dados</h4>
            <p class="media-artist">As primeiras audições vão preencher este espaço</p>
            <p class="media-play-count">— reproduções no mês</p>
          </div>
          <span class="album-rank">${rank}</span>
        </article>`;
    }).join("");

    return `
      <section class="month-category music-category music-placeholder" aria-label="Música">
        <h3 class="category-heading">
          <span>Música</span>
          <span>03</span>
          <a class="music-source" href="https://www.last.fm/user/danielnbl" target="_blank" rel="noopener noreferrer">LAST.FM ↗</a>
        </h3>
        <p class="music-caption">TOP 3 · ÁLBUNS MAIS OUVIDOS NO MÊS</p>
        ${rows}
      </section>`;
  }

  function observeRevealTargets() {
    const targets = list.querySelectorAll(".month-section, .month-category");
    if (!("IntersectionObserver" in window) || window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      targets.forEach(target => target.classList.add("is-visible"));
      return;
    }

    if (revealObserver) revealObserver.disconnect();
    revealObserver = new IntersectionObserver(items => {
      items.forEach(item => {
        if (item.isIntersecting) {
          item.target.classList.add("is-visible");
          revealObserver.unobserve(item.target);
        }
      });
    }, { threshold: 0.08, rootMargin: "0px 0px -24px 0px" });

    targets.forEach(target => {
      target.classList.remove("is-visible");
      target.classList.add("scroll-reveal");
      revealObserver.observe(target);
    });
  }

  function renderEntries() {
    const visible = entries.filter(entry => entry.year === activeYear &&
      (activeCategory === "All" || entry.category === activeCategory));

    const months = new Map();
    for (const entry of visible) {
      const [year, month, day] = entry.date.split(".").map(Number);
      const date = new Date(year, month - 1, day);
      const key = `${year}-${String(month).padStart(2, "0")}`;
      if (!months.has(key)) months.set(key, { date, entries: [] });
      months.get(key).entries.push(entry);
    }

    const monthSections = [...months.entries()].sort((a, b) => monthOrder === "asc" ? a[0].localeCompare(b[0]) : b[0].localeCompare(a[0]));
    const latestMonthKey = monthSections[0]?.[0];
    const renderMusicPlaceholderOnly = activeYear === new Date().getFullYear() &&
      activeCategory === "Music" && monthSections.length === 0;

    if (renderMusicPlaceholderOnly) {
      const now = new Date();
      const key = `${activeYear}-${String(now.getMonth() + 1).padStart(2, "0")}`;
      const date = new Date(activeYear, now.getMonth(), 1);
      list.innerHTML = `
        <section class="month-section" aria-labelledby="month-${key}">
          <header class="month-heading">
            <h2 id="month-${key}">${monthFormatter.format(date)}</h2>
            <span>0 itens</span>
          </header>
          ${musicPlaceholderMarkup()}
        </section>`;
      empty.hidden = true;
      observeRevealTargets();
      return;
    }

    let globalColorIndex = 0;
    const totalVisibleEntries = monthSections.reduce((total, [, month]) => total + month.entries.length, 0);

    list.innerHTML = monthSections.map(([key, month]) => {
      const monthTitle = monthFormatter.format(month.date);
      const monthEntries = month.entries.sort((a, b) => {
        if (a.category === "Music" && b.category === "Music") return (a.rank || 99) - (b.rank || 99);
        return b.date.localeCompare(a.date);
      });
      const groupedCategories = categories.filter(category => category !== "All" &&
        monthEntries.some(entry => entry.category === category) &&
        (activeCategory === "All" || activeCategory === category));

      const categorySections = groupedCategories.map(category => {
        const categoryEntries = monthEntries.filter(entry => entry.category === category);
        const musicCategory = category === "Music";
        return `
          <section class="month-category${musicCategory ? " music-category" : ""}" aria-label="${categoryLabels[category]}">
            <h3 class="category-heading">
              <span>${categoryLabels[category]}</span>
              <span>${String(categoryEntries.length).padStart(2, "0")}</span>
              ${musicCategory ? '<a class="music-source" href="https://www.last.fm/user/danielnbl" target="_blank" rel="noopener noreferrer">LAST.FM ↗</a>' : ""}
            </h3>
            ${musicCategory ? '<p class="music-caption">TOP 3 · ÁLBUNS MAIS OUVIDOS NO MÊS</p>' : ""}
            ${categoryEntries.map((entry, index) => {
              const [year, monthNumber, day] = entry.date.split(".").map(Number);
              const displayDate = dateFormatter.format(new Date(year, monthNumber - 1, day)).replace(".", "").toUpperCase();
              const isAlbum = entry.category === "Music" && Number(entry.playCount) > 0;
              const rank = String(entry.rank || index + 1).padStart(2, "0");
              const progress = totalVisibleEntries > 1 ? globalColorIndex / (totalVisibleEntries - 1) : 0;
              const colorLevel = 0.9 - (progress * 0.85);
              globalColorIndex += 1;
              const coverMarkup = isAlbum
                ? (entry.coverImage
                  ? `<div class="cover album-cover has-image" aria-hidden="true"><img src="${escapeHtml(assetUrl(entry.coverImage))}" alt="" loading="lazy"></div>`
                  : `<div class="cover album-cover album-cover-placeholder" aria-hidden="true"><span>${rank}</span></div>`)
                : (entry.coverImage
                  ? `<div class="cover has-image" aria-hidden="true"><img src="${escapeHtml(assetUrl(entry.coverImage))}" alt="" loading="lazy"></div>`
                  : (entry.mark
                    ? `<div class="cover mark-cover" aria-hidden="true"><span>${escapeHtml(entry.mark)}</span></div>`
                    : ""));
              return `
                <article class="media-row${coverMarkup ? "" : " no-cover"}${isAlbum ? " music-row" : ""}" style="--row-index:${index}; --color-level:${colorLevel}">
                  ${coverMarkup}
                  <div class="media-copy">
                    <h2 class="media-title">
                      ${entry.url ? `<a href="${escapeHtml(entry.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(entry.title)}</a>` : escapeHtml(entry.title)}
                      ${entry.gameStatus && entry.platform ? `<span class="platform-info" tabindex="0" role="note" aria-label="Plataforma: ${escapeHtml(entry.platform)}"><span aria-hidden="true">i</span><span class="platform-tooltip" role="tooltip">${escapeHtml(entry.platform)}</span></span>` : ""}
                    </h2>
                    ${entry.artist ? `<p class="media-artist">${escapeHtml(entry.artist)}</p>` : ""}
                    ${entry.author ? `<p class="media-author">${escapeHtml(entry.author)}</p>` : ""}
                    ${entry.platform && !entry.gameStatus ? `<p class="media-platform">${escapeHtml(entry.platform)}</p>` : ""}
                    ${entry.playCount ? `<p class="media-play-count">${entry.playCount} reproduções no mês</p>` : `<div class="media-rating" aria-label="${entry.rating ? entry.rating + ' de 5 estrelas' : 'Sem avaliação'}">${stars(entry.rating)}</div>`}
                    ${(entry.gameStatus || entry.readingStatus) ? `<p class="media-date media-status">${escapeHtml((entry.gameStatus || entry.readingStatus).toUpperCase())}</p>` : ""}
                  </div>
                  <div class="media-actions">
                    ${isAlbum
                      ? `<span class="album-rank" aria-label="Posição ${rank}">${rank}</span>`
                      : `<span class="media-date media-date-side">${displayDate}</span>${entry.comment ? `<button class="comment-button" type="button" data-comment="${escapeHtml(entry.id)}" aria-label="Ler comentário sobre ${escapeHtml(entry.title)}"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 4.5A1.5 1.5 0 0 1 4.5 3h11A1.5 1.5 0 0 1 17 4.5v8a1.5 1.5 0 0 1-1.5 1.5H8l-4.5 3v-3.2A1.5 1.5 0 0 1 3 12.5z"/></svg></button>` : ""}`}
                  </div>
                </article>`;
            }).join("")}
          </section>`;
      }).join("");

      const showMusicPlaceholder = activeYear === new Date().getFullYear() &&
        activeCategory === "All" && key === latestMonthKey &&
        !monthEntries.some(entry => entry.category === "Music");

      return `
        <section class="month-section" aria-labelledby="month-${key}">
          <header class="month-heading">
            <h2 id="month-${key}">${monthTitle}</h2>
            <span>${monthEntries.length} ${monthEntries.length === 1 ? "item" : "itens"}</span>
          </header>
          ${categorySections}
          ${showMusicPlaceholder ? musicPlaceholderMarkup() : ""}
        </section>`;
    }).join("");

    empty.hidden = visible.length > 0 || renderMusicPlaceholderOnly;
    observeRevealTargets();
  }

  function transitionEntries() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      renderEntries();
      return;
    }
    list.classList.add("is-changing");
    window.clearTimeout(renderTimer);
    renderTimer = window.setTimeout(() => {
      renderEntries();
      list.classList.remove("is-changing");
      list.classList.add("is-entering");
      window.requestAnimationFrame(() => {
        window.requestAnimationFrame(() => list.classList.remove("is-entering"));
      });
    }, 150);
  }

  function setYear(year) {
    activeYear = Number(year);
    renderYears();
    transitionEntries();
  }

  function openComment(entry) {
    if (!entry || !entry.comment) return;
    lastFocused = document.activeElement;
    $("drawer-art").hidden = !entry.coverImage;
    if (entry.coverImage) $("drawer-art").innerHTML = `<img src="${escapeHtml(assetUrl(entry.coverImage))}" alt="">`;
    $("drawer-source").textContent = entry.source;
    $("drawer-title").innerHTML = entry.url
      ? `<a href="${escapeHtml(entry.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(entry.title)}</a>`
      : escapeHtml(entry.title);
    $("drawer-meta").textContent = [categoryLabels[entry.category] || entry.category, entry.platform || "", entry.date, entry.rating ? starsText(entry.rating) : ""].filter(Boolean).join("  ·  ");
    $("drawer-comment").textContent = entry.comment;
    window.clearTimeout(drawerCloseTimer);
    backdrop.hidden = false;
    document.body.style.overflow = "hidden";
    window.requestAnimationFrame(() => backdrop.classList.add("is-open"));
    $("drawer-close").focus();
  }

  function starsText(rating) { return String(rating) + " de 5 estrelas"; }

  function closeDrawer() {
    if (backdrop.hidden) return;
    backdrop.classList.remove("is-open");
    const finishClose = () => {
      backdrop.hidden = true;
      document.body.style.overflow = "";
      if (lastFocused && typeof lastFocused.focus === "function") lastFocused.focus();
    };
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      finishClose();
    } else {
      window.clearTimeout(drawerCloseTimer);
      drawerCloseTimer = window.setTimeout(finishClose, 260);
    }
  }

  yearTrack.addEventListener("click", event => {
    const button = event.target.closest("[data-year]");
    if (button) setYear(button.dataset.year);
  });

  monthOrderToggle.addEventListener("click", () => {
    monthOrder = monthOrder === "desc" ? "asc" : "desc";
    const januaryFirst = monthOrder === "asc";
    monthOrderToggle.classList.toggle("is-ascending", januaryFirst);
    monthOrderToggle.setAttribute("aria-label", januaryFirst
      ? "Mostrar meses de dezembro a janeiro"
      : "Mostrar meses de janeiro a dezembro");
    monthOrderToggle.title = januaryFirst
      ? "Mostrar dezembro primeiro"
      : "Mostrar janeiro primeiro";
    renderEntries();
  });

  document.addEventListener("click", event => {
    const commentButton = event.target.closest("[data-comment]");
    if (commentButton) openComment(entries.find(entry => entry.id === commentButton.dataset.comment));
    if (event.target === backdrop) closeDrawer();
  });
  $("drawer-close").addEventListener("click", closeDrawer);
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !backdrop.hidden) closeDrawer();
    if (event.key === "ArrowLeft" && backdrop.hidden && !["INPUT","TEXTAREA","SELECT"].includes(document.activeElement.tagName)) {
      const index = years.indexOf(activeYear);
      if (index < years.length - 1) setYear(years[index + 1]);
    }
    if (event.key === "ArrowRight" && backdrop.hidden && !["INPUT","TEXTAREA","SELECT"].includes(document.activeElement.tagName)) {
      const index = years.indexOf(activeYear);
      if (index > 0) setYear(years[index - 1]);
    }
  });

  async function loadSafely(label, loader) {
    try {
      await loader();
    } catch (error) {
      console.error(`[media] ${label} could not be loaded:`, error);
    }
  }

  function finishPageLoading() {
    // The hero and navigation are critical content: keep them visible immediately.
    $("site-content")?.setAttribute("aria-busy", "false");
    document.querySelector(".hero-now")?.classList.add("is-revealed");
  }

  (async () => {
    const currentYear = new Date().getFullYear();

    // Render immediately with the local/manual entries. The interface must not
    // wait for a network request just to become visible.
    years = [...new Set(entries.map(entry => entry.year))].sort((a, b) => b - a);
    if (!years.includes(activeYear)) activeYear = years[0] || currentYear;
    renderYears();
    renderEntries();
    updateHeroHighlights(null);
    finishPageLoading();

    // All remote archives load in the background after first paint.
    const backgroundLoads = [
      loadSafely(`Letterboxd ${currentYear}`, () => loadLetterboxdCurrentYear(currentYear)),
      loadSafely("Last.fm", loadLastFm),
      loadSafely("Letterboxd 2012–2019", loadLetterboxdYearsBefore2020)
    ];

    for (let year = currentYear - 1; year >= 2020; year--) {
      backgroundLoads.push(year === 2025
        ? loadSafely("Letterboxd 2025", loadLetterboxd2025)
        : loadSafely(`Letterboxd ${year}`, () => loadLetterboxdYear(year)));
    }

    await Promise.all(backgroundLoads);
    await loadSafely("TMDb movie posters", loadMoviePosters);

    years = [...new Set(entries.map(entry => entry.year))].sort((a, b) => b - a);
    if (!years.includes(activeYear)) activeYear = years[0] || currentYear;
    renderYears();
    renderEntries();
    updateHeroHighlights(lastfmIndex);
  })();

})();