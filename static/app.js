(() => {
  const parseAllSymptoms = () => {
    const el = document.getElementById("ALL_SYMPTOMS");
    if (!el) return [];
    try {
      return JSON.parse(el.textContent || "[]");
    } catch {
      return [];
    }
  };

  const ALL = parseAllSymptoms();
  const ALL_SET = new Set(ALL);

  const CATEGORIES = {
    General: new Set(["fever","high_fever","chills","fatigue","night_sweats","weight_loss","swollen_lymph_nodes"]),
    Respiratory: new Set(["cough","dry_cough","productive_cough","sore_throat","runny_nose","nasal_congestion","sneezing","shortness_of_breath","chest_pain","chest_tightness","rapid_breathing"]),
    Digestive: new Set(["nausea","vomiting","diarrhea","abdominal_pain","loss_of_appetite","bloating","constipation","yellowing_skin","dark_urine","pale_stools"]),
    Neurological: new Set(["headache","dizziness","confusion","blurred_vision","stiff_neck","loss_of_smell","loss_of_taste","insomnia","anxiety"]),
    Skin: new Set(["skin_rash","itching","hives","redness","swelling","eye_redness"]),
  };

  const els = {
    chips: document.getElementById("chips"),
    countPill: document.getElementById("countPill"),
    search: document.getElementById("symptomSearch"),
    descBox: document.getElementById("descBox"),
    clearSearchBtn: document.getElementById("clearSearchBtn"),
    suggestionsList: document.getElementById("suggestionsList"),
    hintText: document.getElementById("hintText"),
    clearAllBtn: document.getElementById("clearAllBtn"),
    predictBtn: document.getElementById("predictBtn"),
    statusPill: document.getElementById("statusPill"),
    emptyState: document.getElementById("emptyState"),
    results: document.getElementById("results"),
    matchedList: document.getElementById("matchedList"),
    predList: document.getElementById("predList"),
    demoFillBtn: document.getElementById("demoFillBtn"),
    themeToggleBtn: document.getElementById("themeToggleBtn"),
  };

  const state = {
    selected: new Set(),
    query: "",
    activeIndex: 0,
    cat: null,
    busy: false,
  };

  const THEME_KEY = "sd_theme";

  const toLabel = (s) =>
    String(s)
      .replaceAll("_", " ")
      .replace(/\b\w/g, (m) => m.toUpperCase());

  const normalize = (s) =>
    String(s || "")
      .trim()
      .toLowerCase()
      .replaceAll(" ", "_");

  const severityToPillClass = (sev) => {
    const v = String(sev || "").toLowerCase();
    if (v.includes("chronic")) return "pill--chronic";
    if (v.startsWith("high")) return "pill--bad";
    if (v.startsWith("moderate")) return "pill--warn";
    return "pill--good";
  };

  const setStatus = (text, kind = "info") => {
    if (!els.statusPill) return;
    els.statusPill.textContent = text;
    els.statusPill.className = "pill " + (kind ? `pill--${kind}` : "");
  };

  const updateCount = () => {
    if (!els.countPill) return;
    const n = state.selected.size;
    els.countPill.textContent = `${n} selected`;
  };

  const renderChips = () => {
    els.chips.innerHTML = "";
    const syms = Array.from(state.selected).sort();
    for (const s of syms) {
      const chip = document.createElement("div");
      chip.className = "chip";
      chip.dataset.value = s;
      chip.innerHTML = `<span>${toLabel(s)}</span>`;

      const x = document.createElement("button");
      x.type = "button";
      x.className = "chip__x";
      x.setAttribute("aria-label", `Remove ${toLabel(s)}`);
      x.textContent = "×";
      x.addEventListener("click", () => {
        state.selected.delete(s);
        updateCount();
        renderChips();
        renderSuggestions();
      });

      chip.appendChild(x);
      els.chips.appendChild(chip);
    }
  };

  const getSuggestions = () => {
    const q = state.query;
    const max = 80;
    const chosen = state.selected;

    let pool = ALL;
    if (state.cat) {
      const catSet = CATEGORIES[state.cat];
      if (catSet) pool = pool.filter((s) => catSet.has(s));
      else if (state.cat === "Other") {
        const known = new Set();
        for (const set of Object.values(CATEGORIES)) for (const s of set) known.add(s);
        pool = pool.filter((s) => !known.has(s));
      }
    }

    const filtered = [];
    for (const s of pool) {
      if (chosen.has(s)) continue;
      if (q) {
        if (!s.includes(q)) continue;
      }
      filtered.push(s);
      if (filtered.length >= max) break;
    }
    return filtered;
  };

  const renderSuggestions = () => {
    const items = getSuggestions();
    els.suggestionsList.innerHTML = "";

    if (!ALL.length) {
      els.hintText.textContent = "Symptoms list unavailable";
      return;
    }

    if (!state.query && !state.cat) {
      els.hintText.textContent = "Type to filter…";
    } else if (state.cat && state.query) {
      els.hintText.textContent = `${state.cat} • ${items.length} shown`;
    } else if (state.cat) {
      els.hintText.textContent = `${state.cat} • ${items.length} shown`;
    } else {
      els.hintText.textContent = `${items.length} shown`;
    }

    state.activeIndex = Math.min(state.activeIndex, Math.max(0, items.length - 1));

    // Listbox wiring
    els.search.setAttribute("aria-expanded", items.length ? "true" : "false");

    if (items.length === 0) {
      const li = document.createElement("li");
      li.className = "sug sug--empty";
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", "false");
      li.setAttribute("aria-disabled", "true");
      li.textContent = "No matches. Try clearing filters or changing the search.";
      els.suggestionsList.appendChild(li);
      els.search.removeAttribute("aria-activedescendant");
      return;
    }

    items.forEach((s, idx) => {
      const li = document.createElement("li");
      li.className = "sug";
      li.setAttribute("role", "option");
      li.setAttribute("aria-selected", idx === state.activeIndex ? "true" : "false");
      li.id = `sug-${idx}`;
      li.dataset.value = s;
      li.innerHTML = `<div class="sug__name">${toLabel(s)}</div><div class="sug__meta">${s}</div>`;

      li.addEventListener("click", () => addSymptom(s));
      els.suggestionsList.appendChild(li);
    });

    const activeId = `sug-${state.activeIndex}`;
    els.search.setAttribute("aria-activedescendant", activeId);
  };

  const addSymptom = (value) => {
    const s = normalize(value);
    if (!s) return;
    if (!ALL_SET.has(s)) return;
    state.selected.add(s);
    updateCount();
    renderChips();
    renderSuggestions();
    els.search.focus();
  };

  const clearAll = () => {
    state.selected.clear();
    if (els.descBox) els.descBox.value = "";
    updateCount();
    renderChips();
    renderSuggestions();
    showEmpty();
    setStatus("Ready", "info");
  };

  const showEmpty = () => {
    els.emptyState.hidden = false;
    els.results.hidden = true;
    els.predList.innerHTML = "";
    els.matchedList.innerHTML = "";
  };

  const showResults = () => {
    els.emptyState.hidden = true;
    els.results.hidden = false;
  };

  const setBusy = (busy) => {
    state.busy = busy;
    els.predictBtn.disabled = busy;
    els.clearAllBtn.disabled = busy;
    els.search.disabled = busy;
    els.clearSearchBtn.disabled = busy;
  };

  const renderMatched = (syms) => {
    els.matchedList.innerHTML = "";
    for (const s of syms) {
      const chip = document.createElement("div");
      chip.className = "chip";
      chip.innerHTML = `<span>${toLabel(s)}</span>`;
      els.matchedList.appendChild(chip);
    }
  };

  const renderPredictions = (preds) => {
    els.predList.innerHTML = "";
    preds.forEach((p, idx) => {
      const card = document.createElement("div");
      card.className = "pred";

      const prob = Math.max(0, Math.min(1, Number(p.probability || 0)));
      const pct = (prob * 100).toFixed(1);
      const sev = String(p.severity || "Mild");

      const sevPill = document.createElement("span");
      sevPill.className = `pill ${severityToPillClass(sev)}`;
      sevPill.textContent = sev;

      card.innerHTML = `
        <div class="pred__top">
          <div class="pred__name">${idx + 1}. ${String(p.disease || "Unknown")}</div>
        </div>
        <div class="bar" aria-label="Probability">
          <div class="bar__fill"></div>
        </div>
        <div class="bar__meta">
          <span>Confidence</span>
          <span><b>${pct}%</b></span>
        </div>
        <div class="pred__desc">${String(p.description || "")}</div>
        <div class="pred__advice"><b>Advice:</b> ${String(p.advice || "")}</div>
      `;

      card.querySelector(".pred__top").appendChild(sevPill);

      els.predList.appendChild(card);

      // trigger animation after paint
      requestAnimationFrame(() => {
        const fill = card.querySelector(".bar__fill");
        if (fill) fill.style.width = `${Math.max(2, Math.round(prob * 100))}%`;
      });
    });
  };

  const predict = async () => {
    if (state.busy) return;
    const desc = (els.descBox && els.descBox.value ? String(els.descBox.value) : "").trim();
    if (state.selected.size === 0 && !desc) {
      setStatus("Add symptoms or a description", "warn");
      (els.descBox || els.search).focus();
      return;
    }

    setBusy(true);
    setStatus("Predicting…", "info");

    try {
      const body = { symptoms: Array.from(state.selected), description: desc };
      const res = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });

      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        setStatus(data.error || "Request failed", "bad");
        showEmpty();
        return;
      }

      const preds = Array.isArray(data.predictions) ? data.predictions : [];
      const used = Array.isArray(data.symptoms) ? data.symptoms : [];

      showResults();
      renderMatched(used);
      renderPredictions(preds);
      setStatus("Done", "good");
    } catch (e) {
      setStatus("Network error", "bad");
      showEmpty();
    } finally {
      setBusy(false);
    }
  };

  const onSearchInput = () => {
    state.query = normalize(els.search.value);
    state.activeIndex = 0;
    renderSuggestions();
  };

  const moveActive = (delta) => {
    const items = getSuggestions();
    if (!items.length) return;
    state.activeIndex = Math.max(0, Math.min(items.length - 1, state.activeIndex + delta));
    renderSuggestions();
    const active = els.suggestionsList.querySelector('[aria-selected="true"]');
    if (active) active.scrollIntoView({ block: "nearest" });
  };

  const addActive = () => {
    const items = getSuggestions();
    if (!items.length) return;
    addSymptom(items[state.activeIndex]);
  };

  const bind = () => {
    els.search.addEventListener("input", onSearchInput);
    els.clearSearchBtn.addEventListener("click", () => {
      els.search.value = "";
      state.query = "";
      state.activeIndex = 0;
      renderSuggestions();
      els.search.focus();
    });
    els.clearAllBtn.addEventListener("click", clearAll);
    els.predictBtn.addEventListener("click", predict);
    els.demoFillBtn.addEventListener("click", () => {
      ["fever","dry_cough","fatigue","sore_throat","chills"].forEach(addSymptom);
      if (els.descBox) els.descBox.value = "High fever with chills, fatigue, sore throat and dry cough.";
      predict();
    });

    if (els.themeToggleBtn) {
      els.themeToggleBtn.addEventListener("click", () => {
        const current = document.body.dataset.theme === "dark" ? "dark" : "light";
        const next = current === "dark" ? "light" : "dark";
        document.body.dataset.theme = next;
        try { localStorage.setItem(THEME_KEY, next); } catch {}
        els.themeToggleBtn.textContent = `Theme: ${next[0].toUpperCase()}${next.slice(1)}`;
      });
    }

    els.search.addEventListener("keydown", (e) => {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        moveActive(1);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        moveActive(-1);
      } else if (e.key === "Enter") {
        e.preventDefault();
        addActive();
      } else if (e.key === "Escape") {
        els.search.value = "";
        state.query = "";
        renderSuggestions();
      }
    });

    document.querySelectorAll(".seg").forEach((btn) => {
      btn.addEventListener("click", () => {
        const cat = btn.dataset.cat ?? "";
        state.cat = cat ? cat : null;
        state.activeIndex = 0;

        document.querySelectorAll(".seg").forEach((b) => b.setAttribute("aria-pressed", "false"));
        btn.setAttribute("aria-pressed", "true");

        renderSuggestions();
        els.search.focus();
      });
    });
  };

  const initTheme = () => {
    let theme = null;
    try { theme = localStorage.getItem(THEME_KEY); } catch {}
    if (theme !== "dark" && theme !== "light") {
      theme = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }
    document.body.dataset.theme = theme;
    if (els.themeToggleBtn) {
      els.themeToggleBtn.textContent = `Theme: ${theme[0].toUpperCase()}${theme.slice(1)}`;
    }
  };

  const init = () => {
    initTheme();
    updateCount();
    renderChips();
    renderSuggestions();
    showEmpty();
    bind();
  };

  init();
})();

