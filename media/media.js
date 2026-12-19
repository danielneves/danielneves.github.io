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
      coverImage: "https://assets.teenvogue.com/photos/6aa14acc207f0581b830ba9c/1%3A1/w_2560%2Cc_limit/intro-keyart-med.jpeg"
    }
  ];
  const categories = ["All", "Games", "Movies", "Series", "Books", "Music", "Other"];
  const categoryLabels = { All: "Tudo", Games: "Jogos", Movies: "Filmes", Series: "Séries", Books: "Livros", Music: "Música", Other: "Outros" };
  const monthFormatter = new Intl.DateTimeFormat("pt-BR", { month: "long", year: "numeric" });
  const dateFormatter = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "short" });
  let years = [...new Set(entries.map(entry => entry.year))].sort((a,b) => b-a);
  let activeYear = years.includes(2026) ? 2026 : (years[0] || new Date().getFullYear());

  async function loadLetterboxd2026() {
    const response = await fetch("./letterboxd-2026.json.gz.b64", { cache: "no-cache" });
    if (!response.ok) throw new Error("Could not load the Letterboxd archive.");
    const encoded = (await response.text()).trim();
    const binary = Uint8Array.from(atob(encoded), char => char.charCodeAt(0));
    if (!("DecompressionStream" in window)) throw new Error("This browser does not support compressed archive loading.");
    const stream = new Blob([binary]).stream().pipeThrough(new DecompressionStream("gzip"));
    const rows = await new Response(stream).json();
    for (const [slug, title, releaseYear, date, rating, comment, rewatch] of rows) {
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
        url: `https://boxd.it/${slug}`
      });
    }
    entries.sort((left, right) => right.date.localeCompare(left.date));
    years = [...new Set(entries.map(entry => entry.year))].sort((left, right) => right-left);
    activeYear = years.includes(2026) ? 2026 : years[0];
    renderYears();
    renderFilters();
    renderEntries();
  }

  async function loadLastFm() {
    const indexResponse = await fetch("./lastfm/index.json", { cache: "no-cache" });
    if (!indexResponse.ok) return;
    const index = await indexResponse.json();
    for (const month of index.months || []) {
      const response = await fetch("./lastfm/" + month.file, { cache: "no-cache" });
      if (!response.ok) continue;
      const snapshot = await response.json();
      for (const album of snapshot.albums || []) {
        entries.push({
          id: "lastfm-" + month.month + "-" + album.rank + "-" + album.artist + "-" + album.name,
          title: album.name, artist: album.artist, category: "Music", year: snapshot.year,
          date: snapshot.year + "." + String(snapshot.month).padStart(2, "0") + ".01",
          playCount: album.play_count, isNewDiscovery: album.is_new_discovery,
          source: "LAST.FM · ARQUIVO MENSAL", coverImage: album.image || "",
          url: album.url || "https://www.last.fm/user/danielnbl"
        });
      }
    }
    entries.sort((left, right) => right.date.localeCompare(left.date));
    years = [...new Set(entries.map(entry => entry.year))].sort((left, right) => right-left);
    activeYear = years.includes(2026) ? 2026 : years[0];
    renderYears(); renderFilters(); renderEntries();
  }

  let activeCategory = "All";
  let lastFocused = null;

  const $ = id => document.getElementById(id);
  const yearSelect = $("year-select");
  const yearTrack = $("year-track");
  const list = $("archive-list");
  const empty = $("empty-state");
  const count = $("entry-count");
  const filterTrigger = $("filter-trigger");
  const filterMenu = $("filter-menu");
  const filterOptions = $("filter-options");
  const backdrop = $("drawer-backdrop");
  const drawer = $("comment-drawer");

  const escapeHtml = value => String(value).replace(/[&<>"']/g, char => ({
    "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
  }[char]));

  function renderYears() {
    yearSelect.innerHTML = years.map(year => `<option value="${year}">${year}</option>`).join("");
    yearSelect.value = String(activeYear);
    yearTrack.innerHTML = years.map(year =>
      `<button type="button" data-year="${year}" aria-current="${year === activeYear ? "true" : "false"}">${year}</button>`
    ).join("");
    $("previous-year").disabled = years.indexOf(activeYear) === years.length - 1;
    $("next-year").disabled = years.indexOf(activeYear) <= 0;
  }

  function renderFilters() {
    filterOptions.innerHTML = categories.map(category =>
      `<button class="filter-option" type="button" data-category="${category}" aria-pressed="${category === activeCategory}">${categoryLabels[category]}</button>`
    ).join("");
    $("filter-dot").hidden = activeCategory === "All";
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

  function renderEntries() {
    const visible = entries.filter(entry => entry.year === activeYear &&
      (activeCategory === "All" || entry.category === activeCategory));
    count.textContent = `${visible.length} ${visible.length === 1 ? "REGISTRO" : "REGISTROS"}`;

    const months = new Map();
    for (const entry of visible) {
      const [year, month, day] = entry.date.split(".").map(Number);
      const date = new Date(year, month - 1, day);
      const key = `${year}-${String(month).padStart(2, "0")}`;
      if (!months.has(key)) months.set(key, { date, entries: [] });
      months.get(key).entries.push(entry);
    }

    const monthSections = [...months.entries()].sort((a, b) => b[0].localeCompare(a[0]));
    list.innerHTML = monthSections.map(([key, month]) => {
      const monthTitle = monthFormatter.format(month.date);
      const monthEntries = month.entries.sort((a, b) => b.date.localeCompare(a.date));
      const groupedCategories = categories.filter(category => category !== "All" &&
        monthEntries.some(entry => entry.category === category) &&
        (activeCategory === "All" || activeCategory === category));

      const categorySections = groupedCategories.map(category => {
        const categoryEntries = monthEntries.filter(entry => entry.category === category);
        return `
          <section class="month-category" aria-label="${categoryLabels[category]}">
            <h3 class="category-heading">${categoryLabels[category]} <span>${categoryEntries.length}</span></h3>
            ${categoryEntries.map((entry, index) => {
              const [year, monthNumber, day] = entry.date.split(".").map(Number);
              const displayDate = dateFormatter.format(new Date(year, monthNumber - 1, day)).replace(".", "").toUpperCase();
              return `
                <article class="media-row${entry.coverImage ? "" : " no-cover"}" style="animation-delay:${index * 25}ms">
                  ${entry.coverImage ? `<div class="cover has-image" aria-hidden="true"><img src="${escapeHtml(entry.coverImage)}" alt="" loading="lazy"></div>` : ""}
                  <div class="media-copy">
                    <h2 class="media-title">${entry.url ? `<a href="${escapeHtml(entry.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(entry.title)}</a>` : escapeHtml(entry.title)}</h2>
                    ${entry.artist ? `<p class="media-artist">${escapeHtml(entry.artist)}</p>` : ""}
                    ${entry.playCount ? `<p class="media-play-count">${entry.playCount} reproduções no mês${entry.isNewDiscovery ? " · primeira descoberta registrada" : ""}</p>` : `<div class="media-rating" aria-label="${entry.rating ? entry.rating + ' de 5 estrelas' : 'Sem avaliação'}">${stars(entry.rating)}</div>`}
                    <p class="media-date">${displayDate}</p>
                  </div>
                  <div class="media-actions">
                    ${entry.comment ? `<button class="comment-button" type="button" data-comment="${escapeHtml(entry.id)}" aria-label="Ler comentário sobre ${escapeHtml(entry.title)}"><svg viewBox="0 0 20 20" aria-hidden="true"><path d="M3 4.5A1.5 1.5 0 0 1 4.5 3h11A1.5 1.5 0 0 1 17 4.5v8a1.5 1.5 0 0 1-1.5 1.5H8l-4.5 3v-3.2A1.5 1.5 0 0 1 3 12.5z"/></svg></button>` : ""}
                  </div>
                </article>`;
            }).join("")}
          </section>`;
      }).join("");

      return `
        <section class="month-section" aria-labelledby="month-${key}">
          <header class="month-heading">
            <h2 id="month-${key}">${monthTitle}</h2>
            <span>${monthEntries.length} ${monthEntries.length === 1 ? "item" : "itens"}</span>
          </header>
          ${categorySections}
        </section>`;
    }).join("");
    empty.hidden = visible.length > 0;
  }

  function setYear(year) {
    activeYear = Number(year);
    renderYears();
    renderEntries();
  }

  function openComment(entry) {
    if (!entry || !entry.comment) return;
    lastFocused = document.activeElement;
    $("drawer-art").hidden = !entry.coverImage;
    if (entry.coverImage) $("drawer-art").innerHTML = `<img src="${escapeHtml(entry.coverImage)}" alt="">`;
    $("drawer-source").textContent = entry.source;
    $("drawer-title").innerHTML = entry.url
      ? `<a href="${escapeHtml(entry.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(entry.title)}</a>`
      : escapeHtml(entry.title);
    $("drawer-meta").textContent = [categoryLabels[entry.category] || entry.category, entry.platform || "", entry.date, entry.rating ? starsText(entry.rating) : ""].filter(Boolean).join("  ·  ");
    $("drawer-comment").textContent = entry.comment;
    backdrop.hidden = false;
    document.body.style.overflow = "hidden";
    $("drawer-close").focus();
  }

  function starsText(rating) { return String(rating) + " de 5 estrelas"; }

  function closeDrawer() {
    backdrop.hidden = true;
    document.body.style.overflow = "";
    if (lastFocused && typeof lastFocused.focus === "function") lastFocused.focus();
  }

  $("previous-year").addEventListener("click", () => {
    const index = years.indexOf(activeYear);
    if (index < years.length - 1) setYear(years[index + 1]);
  });
  $("next-year").addEventListener("click", () => {
    const index = years.indexOf(activeYear);
    if (index > 0) setYear(years[index - 1]);
  });
  yearSelect.addEventListener("change", event => setYear(event.target.value));
  yearTrack.addEventListener("click", event => {
    const button = event.target.closest("[data-year]");
    if (button) setYear(button.dataset.year);
  });
  filterTrigger.addEventListener("click", () => {
    const expanded = filterTrigger.getAttribute("aria-expanded") === "true";
    filterTrigger.setAttribute("aria-expanded", String(!expanded));
    filterMenu.hidden = expanded;
  });
  filterOptions.addEventListener("click", event => {
    const button = event.target.closest("[data-category]");
    if (!button) return;
    activeCategory = button.dataset.category;
    renderFilters();
    renderEntries();
  });
  document.addEventListener("click", event => {
    if (!event.target.closest(".filter-wrap")) {
      filterMenu.hidden = true;
      filterTrigger.setAttribute("aria-expanded", "false");
    }
    const commentButton = event.target.closest("[data-comment]");
    if (commentButton) openComment(entries.find(entry => entry.id === commentButton.dataset.comment));
    if (event.target === backdrop) closeDrawer();
  });
  $("drawer-close").addEventListener("click", closeDrawer);
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !backdrop.hidden) closeDrawer();
    if (event.key === "ArrowLeft" && !backdrop.hidden === false && !["INPUT","TEXTAREA","SELECT"].includes(document.activeElement.tagName)) {
      const index = years.indexOf(activeYear);
      if (index < years.length - 1) setYear(years[index + 1]);
    }
    if (event.key === "ArrowRight" && !backdrop.hidden === false && !["INPUT","TEXTAREA","SELECT"].includes(document.activeElement.tagName)) {
      const index = years.indexOf(activeYear);
      if (index > 0) setYear(years[index - 1]);
    }
  });

  loadLetterboxd2026().then(() => loadLastFm()).catch(error => {
    console.error(error);
    count.textContent = "ARCHIVE UNAVAILABLE";
    empty.hidden = false;
    empty.querySelector("p").textContent = "Não foi possível carregar o arquivo.";
    empty.querySelector("span:last-child").textContent = "Atualize a página e tente novamente.";
  });
})();