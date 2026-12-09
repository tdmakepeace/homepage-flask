(function () {
  "use strict";

  const weatherContent = document.getElementById("weather-content");
  const newsContent = document.getElementById("news-content");
  const historyContent = document.getElementById("history-content");
  const rugbyContent = document.getElementById("rugby-content");
  const linksList = document.getElementById("links-list");
  const addLinkForm = document.getElementById("add-link-form");
  const locationSearch = document.getElementById("location-search");
  const locationResults = document.getElementById("location-results");
  const officeTempContent = document.getElementById("office-temp-content");
  const officeTempRefresh = document.getElementById("office-temp-refresh");
  const bingContent = document.getElementById("bing-content");
  const bingRefresh = document.getElementById("bing-refresh");
  const nasaContent = document.getElementById("nasa-content");
  const nasaRefresh = document.getElementById("nasa-refresh");
  const rugbyRefresh = document.getElementById("rugby-refresh");
  const internationalRugbyContent = document.getElementById("international-rugby-content");
  const internationalRugbyRefresh = document.getElementById("international-rugby-refresh");
  const weatherRefresh = document.getElementById("weather-refresh");
  const newsRefresh = document.getElementById("news-refresh");
  const nicDocsContent = document.getElementById("nic-docs-content");
  const nicDocsRefresh = document.getElementById("nic-docs-refresh");
  const amdNewsContent = document.getElementById("amd-news-content");
  const amdNewsRefresh = document.getElementById("amd-news-refresh");
  const searchAnalysisContent = document.getElementById("search-analysis-content");
  const searchAnalysisRefresh = document.getElementById("search-analysis-refresh");
  const searchAnalysisForm = document.getElementById("search-analysis-form");
  const searchAnalysisQuery = document.getElementById("search-analysis-query");
  const searchAnalysisSubmit = document.getElementById("search-analysis-submit");
  const historyRefresh = document.getElementById("history-refresh");
  const linksRefresh = document.getElementById("links-refresh");
  const stocksRefresh = document.getElementById("stocks-refresh");

  // Auto-refresh intervals (seconds → ms). Links has manual refresh only.
  const SECTION_INTERVALS_MS = {
    weather: 1800 * 1000,
    news: 360 * 1000,
    "nic-docs": 3600 * 1000,
    "amd-news": 3600 * 1000,
    history: 43200 * 1000,
    rugby: 3600 * 1000,
    "international-rugby": 3600 * 1000,
    "office-temp": 60 * 1000,
    bing: 43200 * 1000,
    nasa: 43200 * 1000,
    stocks: 30 * 1000,
  };
  const sectionTimers = {};
  const themeToggle = document.getElementById("theme-toggle");
  const clockTime = document.getElementById("clock-time");
  const clockDate = document.getElementById("clock-date");
  const greeting = document.getElementById("greeting");
  const worldClocksList = document.getElementById("world-clocks-list");
  const clockAddBtn = document.getElementById("clock-add-btn");
  const clockAddPanel = document.getElementById("clock-add-panel");
  const clockAddCancel = document.getElementById("clock-add-cancel");
  const clockLocationSearch = document.getElementById("clock-location-search");
  const clockLocationResults = document.getElementById("clock-location-results");

  const stocksList = document.getElementById("stocks-list");
  const stockAddBtn = document.getElementById("stock-add-btn");
  const stockAddPanel = document.getElementById("stock-add-panel");
  const stockAddCancel = document.getElementById("stock-add-cancel");
  const stockSearch = document.getElementById("stock-search");
  const stockResults = document.getElementById("stock-results");
  const stockModal = document.getElementById("stock-modal");
  const stockChartCanvas = document.getElementById("stock-chart");
  const stockChartTooltip = document.getElementById("stock-chart-tooltip");
  const stockChartStatus = document.getElementById("stock-chart-status");
  const worldClocksBar = document.querySelector(".world-clocks-bar");
  const stocksBar = document.querySelector(".stocks-bar");

  const maxTimezoneClocks = window.maxTimezoneClocks || 5;
  const maxStocks = window.maxStocks || 12;

  let officeTempData = null;
  let officeChartObserver = null;
  let stockSearchTimeout = null;
  let clocksCarousel = null;
  let stocksCarousel = null;
  let activeStock = null;
  let activeRange = "1d";
  let currentChart = null;

  let defaultLocation = window.initialLocation || {
    name: "Epsom, Surrey",
    latitude: 51.336,
    longitude: -0.267,
  };

  let currentLocation = { ...defaultLocation };

  let searchTimeout = null;
  let clockSearchTimeout = null;
  let weatherData = null;
  let selectedWeatherDate = null;
  let analysisPollTimer = null;
  let analysisBusy = false;

  function todayDateString() {
    const now = new Date();
    const year = now.getFullYear();
    const month = String(now.getMonth() + 1).padStart(2, "0");
    const day = String(now.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
  }

  function currentHourString() {
    const now = new Date();
    return `${String(now.getHours()).padStart(2, "0")}:00`;
  }

  function formatFullDate(dateStr) {
    const date = new Date(dateStr + "T12:00:00");
    return date.toLocaleDateString("en-GB", {
      weekday: "long",
      day: "numeric",
      month: "long",
    });
  }

  function isRainCode(code) {
    return [51, 53, 55, 61, 63, 65, 80, 81, 82, 95, 96, 99].includes(code);
  }

  function isSnowCode(code) {
    return [71, 73, 75].includes(code);
  }

  function weatherIconSvg(code, isDay) {
    if (isDay === 0) {
      return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 14.5A8.5 8.5 0 1 1 9.5 3 7 7 0 0 0 21 14.5z"/></svg>';
    }
    if (isRainCode(code)) {
      return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.5 19a4.5 4.5 0 0 0 0-9 5.8 5.8 0 0 0-11.3 1.5A4.5 4.5 0 0 0 6.5 19h11z"/><path d="M8 19v2M12 19v2M16 19v2"/></svg>';
    }
    if (isSnowCode(code)) {
      return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.5 19a4.5 4.5 0 0 0 0-9 5.8 5.8 0 0 0-11.3 1.5A4.5 4.5 0 0 0 6.5 19h11z"/><path d="M12 10v4M10 12h4"/></svg>';
    }
    if (code === 0 || code === 1) {
      return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>';
    }
    if (code === 2) {
      return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.5 19a4.5 4.5 0 0 0 0-9 5.8 5.8 0 0 0-11.3 1.5A4.5 4.5 0 0 0 6.5 19h11z"/><circle cx="17" cy="7" r="3"/></svg>';
    }
    if (code >= 95) {
      return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.5 19a4.5 4.5 0 0 0 0-9 5.8 5.8 0 0 0-11.3 1.5A4.5 4.5 0 0 0 6.5 19h11z"/><path d="M13 16l-2 4h3l-2 4"/></svg>';
    }
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17.5 19a4.5 4.5 0 0 0 0-9 5.8 5.8 0 0 0-11.3 1.5A4.5 4.5 0 0 0 6.5 19h11z"/></svg>';
  }

  function iconClass(code, isDay) {
    if (isDay === 0) return "";
    if (isRainCode(code) || isSnowCode(code) || code >= 95) return "icon-rain";
    if (code === 0 || code === 1) return "icon-sun";
    return "";
  }

  function renderHourlyTimeline(dateStr) {
    const hourly = (weatherData && weatherData.hourly && weatherData.hourly[dateStr]) || [];
    if (!hourly.length) {
      return '<p class="empty-msg">No hourly data for this day.</p>';
    }

    const nowHour = currentHourString();
    const isToday = dateStr === todayDateString();

    return `
      <div class="hourly-timeline">
        ${hourly
          .map((hour) => {
            const rainChance = hour.precipitation_probability ?? 0;
            const rainAmount = hour.precipitation ?? 0;
            const sunshine = hour.sunshine_minutes ?? 0;
            const cloud = hour.cloud_cover ?? 0;
            const isNow = isToday && hour.time === nowHour;
            const iconCls = iconClass(hour.weather_code, hour.is_day);

            let detail = "";
            if (rainChance > 0 || rainAmount > 0) {
              detail += `<div class="hour-rain">${rainChance}%${rainAmount > 0 ? ` · ${rainAmount.toFixed(1)}mm` : ""}</div>`;
            }
            if (hour.is_day === 1 && sunshine > 0) {
              detail += `<div class="hour-sun">${sunshine}m sun</div>`;
            } else if (hour.is_day === 1 && cloud > 0 && !isRainCode(hour.weather_code)) {
              detail += `<div class="hour-cloud">${cloud}% cloud</div>`;
            }

            return `
              <div class="hour-slot${isNow ? " is-now" : ""}${hour.is_day === 0 ? " is-night" : ""}">
                <div class="hour-time">${hour.time}</div>
                <div class="hour-icon ${iconCls}">${weatherIconSvg(hour.weather_code, hour.is_day)}</div>
                <div class="hour-temp">${Math.round(hour.temperature ?? 0)}°</div>
                ${detail}
              </div>`;
          })
          .join("")}
      </div>
    `;
  }

  function renderWeather() {
    if (!weatherData) return;

    const current = weatherData.current || {};
    const daily = (weatherData.daily || []).slice(0, 7);
    const activeDate = selectedWeatherDate || daily[0]?.date || todayDateString();

    const atDefault = isDefaultLocation();
    const defaultControl = atDefault
      ? `<span class="weather-home-badge" title="This is your home location">
           <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 9.5L12 3l9 6.5V20a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1V9.5z"/></svg>
           Home
         </span>`
      : `<button type="button" id="set-default-btn" class="btn-set-default">Set as default</button>`;

    weatherContent.innerHTML = `
      <div class="weather-current">
        <div>
          <p class="weather-location">
            <span>${escapeHtml(currentLocation.name)}</span>
            ${defaultControl}
          </p>
          <p class="weather-temp">${Math.round(current.temperature ?? 0)}°C</p>
          <p class="weather-desc">${escapeHtml(current.description || "")}</p>
        </div>
        <div class="weather-meta">
          <span>Feels like ${Math.round(current.apparent_temperature ?? 0)}°C</span>
          <span>Humidity ${current.humidity ?? "-"}%</span>
          <span>Wind ${Math.round(current.wind_speed ?? 0)} km/h</span>
        </div>
      </div>
      <div class="weather-forecast">
        ${daily
          .map(
            (day) => `
          <div class="forecast-day${day.date === activeDate ? " is-selected" : ""}" data-date="${day.date}" role="button" tabindex="0" aria-pressed="${day.date === activeDate}">
            <div class="day-name">${formatDay(day.date)}</div>
            <div>${escapeHtml(day.description || "")}</div>
            <div class="day-temps">${Math.round(day.temp_max ?? 0)}° / ${Math.round(day.temp_min ?? 0)}°</div>
            <div class="day-temps">${day.precipitation_probability ?? 0}% rain</div>
          </div>`
          )
          .join("")}
      </div>
      <div class="hourly-section">
        <div class="hourly-header">
          <h3>View of the day</h3>
          <span class="hourly-date-label">${formatFullDate(activeDate)}</span>
        </div>
        ${renderHourlyTimeline(activeDate)}
      </div>
    `;

    const setDefaultBtn = weatherContent.querySelector("#set-default-btn");
    if (setDefaultBtn) {
      setDefaultBtn.addEventListener("click", () => handleSetDefault(setDefaultBtn));
    }

    weatherContent.querySelectorAll(".forecast-day").forEach((dayEl) => {
      dayEl.addEventListener("click", () => selectWeatherDay(dayEl.dataset.date));
      dayEl.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          selectWeatherDay(dayEl.dataset.date);
        }
      });
    });

    const nowSlot = weatherContent.querySelector(".hour-slot.is-now");
    if (nowSlot) {
      nowSlot.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
    }
  }

  function selectWeatherDay(dateStr) {
    selectedWeatherDate = dateStr;
    renderWeather();
  }

  function isDefaultLocation() {
    return (
      Math.abs(currentLocation.latitude - defaultLocation.latitude) < 1e-6 &&
      Math.abs(currentLocation.longitude - defaultLocation.longitude) < 1e-6
    );
  }

  async function handleSetDefault(button) {
    button.disabled = true;
    button.textContent = "Saving...";
    try {
      const saved = await setDefaultLocation(currentLocation);
      defaultLocation = {
        name: saved.name,
        latitude: saved.latitude,
        longitude: saved.longitude,
      };
      renderWeather();
    } catch (err) {
      button.disabled = false;
      button.textContent = "Set as default";
      alert(err.message);
    }
  }

  async function loadWeather(options = {}) {
    const forceRefresh = Boolean(options.forceRefresh);
    const background = Boolean(options.background);
    setRefreshLoading(weatherRefresh, true);
    if (!background) showSkeleton(weatherContent);
    try {
      let res;
      if (forceRefresh) {
        res = await fetch("/api/weather/refresh", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            lat: currentLocation.latitude,
            lon: currentLocation.longitude,
          }),
        });
      } else {
        res = await fetch(
          `/api/weather?lat=${currentLocation.latitude}&lon=${currentLocation.longitude}`
        );
      }
      if (!res.ok) throw new Error("Failed to load weather");
      weatherData = await res.json();
      if (!selectedWeatherDate) {
        selectedWeatherDate = weatherData.daily?.[0]?.date || todayDateString();
      }
      renderWeather();
    } catch (err) {
      if (!background) {
        weatherContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
      }
    } finally {
      setRefreshLoading(weatherRefresh, false);
    }
  }

  function initTheme() {
    const saved = localStorage.getItem("theme") || "dark";
    document.documentElement.setAttribute("data-theme", saved);
  }

  function toggleTheme() {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
  }

  function updateClock() {
    const now = new Date();
    clockTime.textContent = now.toLocaleTimeString("en-GB", {
      hour: "2-digit",
      minute: "2-digit",
    });
    clockDate.textContent = now.toLocaleDateString("en-GB", {
      weekday: "long",
      day: "numeric",
      month: "long",
      year: "numeric",
    });

    const hour = now.getHours();
    let message = "Good evening";
    if (hour < 12) message = "Good morning";
    else if (hour < 17) message = "Good afternoon";
    greeting.textContent = message;
    updateWorldClocks();
  }

  function formatWorldClockTime(timezone) {
    return new Intl.DateTimeFormat("en-GB", {
      timeZone: timezone,
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    }).format(new Date());
  }

  function formatWorldClockOffset(timezone) {
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: timezone,
      timeZoneName: "shortOffset",
    }).formatToParts(new Date());
    const offset = parts.find((part) => part.type === "timeZoneName");
    return offset ? offset.value.replace("GMT", "UTC") : "";
  }

  function updateWorldClocks() {
    if (!worldClocksList) return;

    worldClocksList.querySelectorAll(".world-clock").forEach((clockEl) => {
      const timezone = clockEl.dataset.timezone;
      if (!timezone) return;
      const timeEl = clockEl.querySelector(".world-clock-time");
      const offsetEl = clockEl.querySelector(".world-clock-offset");
      if (timeEl) timeEl.textContent = formatWorldClockTime(timezone);
      if (offsetEl) offsetEl.textContent = formatWorldClockOffset(timezone);
    });
  }

  function updateClockAddButton() {
    if (!clockAddBtn || !worldClocksList) return;
    const count = worldClocksList.querySelectorAll(".world-clock").length;
    clockAddBtn.disabled = count >= maxTimezoneClocks;
    clockAddBtn.title = count >= maxTimezoneClocks
      ? `Maximum of ${maxTimezoneClocks} clocks`
      : "Add timezone";
  }

  function updateWorldClocksEmptyState() {
    if (!worldClocksList) return;
    const hasClocks = worldClocksList.querySelector(".world-clock");
    let emptyEl = worldClocksList.querySelector(".world-clocks-empty");
    if (!hasClocks) {
      if (!emptyEl) {
        emptyEl = document.createElement("p");
        emptyEl.className = "world-clocks-empty";
        emptyEl.textContent = "Add up to 5 world clocks";
        worldClocksList.appendChild(emptyEl);
      }
    } else if (emptyEl) {
      emptyEl.remove();
    }
    updateClockAddButton();
  }

  function appendWorldClock(clock) {
    const emptyEl = worldClocksList.querySelector(".world-clocks-empty");
    if (emptyEl) emptyEl.remove();

    const clockEl = document.createElement("div");
    clockEl.className = "world-clock";
    clockEl.dataset.id = clock.id;
    clockEl.dataset.timezone = clock.timezone;
    clockEl.innerHTML = `
      <button type="button" class="world-clock-remove" aria-label="Remove ${escapeAttr(clock.name)}">&times;</button>
      <span class="world-clock-name">${escapeHtml(clock.name)}</span>
      <span class="world-clock-time">--:--</span>
      <span class="world-clock-offset"></span>
    `;
    const track = clocksCarousel?.track || worldClocksList;
    track.appendChild(clockEl);
    updateWorldClocks();
    updateClockAddButton();
  }

  function getCarouselTrack(listEl, trackClass, itemSelector) {
    let track = listEl.querySelector(`:scope > .${trackClass}`);
    if (!track) {
      track = document.createElement("div");
      track.className = trackClass;
      listEl.querySelectorAll(itemSelector).forEach((item) => track.appendChild(item));
      listEl.insertBefore(track, listEl.firstChild);
    }
    return track;
  }

  // Continuous seamless loop ("marquee"): items glide at a constant speed and
  // wrap around endlessly by duplicating the set, so there is no stop/jump-back.
  function bindCarouselMarquee(listEl, { trackClass, itemSelector, speed = 40 }) {
    if (!listEl) return null;

    const track = getCarouselTrack(listEl, trackClass, itemSelector);
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    track.style.transition = "none";

    let offset = 0;
    let setWidth = 0;
    let rafId = null;
    let lastTs = 0;
    let hovered = false;
    let active = false;

    function realItems() {
      return Array.from(track.children).filter(
        (c) => c.nodeType === 1 && c.matches(itemSelector) && !c.hasAttribute("data-carousel-clone")
      );
    }

    function removeClones() {
      track.querySelectorAll("[data-carousel-clone]").forEach((el) => el.remove());
    }

    function gap() {
      return parseFloat(getComputedStyle(track).gap) || 8;
    }

    function needsMarquee(items) {
      if (items.length < 2) return false;
      const visual =
        items.reduce((sum, el) => sum + el.offsetWidth, 0) + gap() * (items.length - 1);
      return visual > listEl.clientWidth + 1;
    }

    function tick(ts) {
      const dt = lastTs ? (ts - lastTs) / 1000 : 0;
      lastTs = ts;
      if (!hovered && !document.hidden && setWidth > 0) {
        offset += speed * dt;
        if (offset >= setWidth) offset -= setWidth;
        track.style.transform = `translateX(${-offset}px)`;
      }
      rafId = requestAnimationFrame(tick);
    }

    function stop() {
      if (rafId) cancelAnimationFrame(rafId);
      rafId = null;
      lastTs = 0;
    }

    function start() {
      if (reduceMotion || !active || rafId) return;
      lastTs = 0;
      rafId = requestAnimationFrame(tick);
    }

    function refresh() {
      removeClones();
      offset = 0;
      track.style.transform = "";

      const items = realItems();
      active = needsMarquee(items);
      if (!active) {
        stop();
        return;
      }

      items.forEach((item) => {
        const clone = item.cloneNode(true);
        clone.setAttribute("data-carousel-clone", "true");
        clone.setAttribute("aria-hidden", "true");
        track.appendChild(clone);
      });

      const firstClone = track.querySelector("[data-carousel-clone]");
      setWidth = firstClone ? firstClone.offsetLeft - items[0].offsetLeft : 0;
      if (setWidth <= 0) {
        setWidth =
          items.reduce((sum, el) => sum + el.offsetWidth, 0) + gap() * items.length;
      }
      start();
    }

    refresh();

    if (typeof ResizeObserver !== "undefined") {
      new ResizeObserver(refresh).observe(listEl);
    }

    if (typeof MutationObserver !== "undefined") {
      const observer = new MutationObserver((mutations) => {
        const realChange = mutations.some((m) =>
          [...m.addedNodes, ...m.removedNodes].some(
            (n) =>
              n.nodeType === 1 &&
              n.matches(itemSelector) &&
              !n.hasAttribute("data-carousel-clone")
          )
        );
        if (realChange) refresh();
      });
      observer.observe(track, { childList: true });
    }

    listEl.addEventListener("mouseenter", () => {
      hovered = true;
    });
    listEl.addEventListener("mouseleave", () => {
      hovered = false;
    });
    document.addEventListener("visibilitychange", () => {
      lastTs = 0;
    });
    window.addEventListener("resize", refresh);

    return { track, refresh, start, stop };
  }

  function showClockAddPanel() {
    if (clockAddBtn.disabled) return;
    hideStockAddPanel();
    clocksCarousel?.stop();
    clockAddPanel.hidden = false;
    clockAddBtn.hidden = true;
    clockLocationSearch.value = "";
    clockLocationResults.hidden = true;
    worldClocksBar?.classList.add("is-add-open");
    clockLocationSearch.focus();
  }

  function hideClockAddPanel() {
    clockAddPanel.hidden = true;
    clockAddBtn.hidden = false;
    clockLocationSearch.value = "";
    clockLocationResults.hidden = true;
    worldClocksBar?.classList.remove("is-add-open");
    clocksCarousel?.start();
  }

  function renderClockLocationResults(results) {
    clockLocationResults.innerHTML = "";
    if (!results.length) {
      clockLocationResults.hidden = true;
      return;
    }

    results.forEach((result) => {
      const li = document.createElement("li");
      li.textContent = result.name;
      li.tabIndex = 0;
      li.addEventListener("click", () => addWorldClock(result));
      li.addEventListener("keydown", (e) => {
        if (e.key === "Enter") addWorldClock(result);
      });
      clockLocationResults.appendChild(li);
    });
    clockLocationResults.hidden = false;
  }

  async function addWorldClock(location) {
    hideClockAddPanel();
    try {
      const res = await fetch("/api/clocks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(location),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to add clock");
      appendWorldClock(data);
    } catch (err) {
      alert(err.message);
    }
  }

  function bindWorldClocks() {
    if (!worldClocksList || !clockAddBtn) return;

    updateWorldClocksEmptyState();
    updateWorldClocks();
    clocksCarousel = bindCarouselMarquee(worldClocksList, {
      trackClass: "world-clocks-track",
      itemSelector: ".world-clock",
    });

    clockAddBtn.addEventListener("click", showClockAddPanel);
    clockAddCancel.addEventListener("click", hideClockAddPanel);

    clockLocationSearch.addEventListener("input", () => {
      clearTimeout(clockSearchTimeout);
      const query = clockLocationSearch.value.trim();
      if (query.length < 2) {
        clockLocationResults.hidden = true;
        return;
      }
      clockSearchTimeout = setTimeout(async () => {
        const results = await searchLocations(query);
        renderClockLocationResults(results);
      }, 300);
    });

    document.addEventListener("click", (e) => {
      if (
        clockAddPanel.hidden ||
        clockAddPanel.contains(e.target) ||
        clockAddBtn.contains(e.target)
      ) {
        return;
      }
      hideClockAddPanel();
    });

    worldClocksList.addEventListener("click", async (e) => {
      const btn = e.target.closest(".world-clock-remove");
      if (!btn) return;
      const clockEl = btn.closest(".world-clock");
      const id = clockEl.dataset.id;
      if (!confirm("Remove this clock?")) return;

      try {
        const res = await fetch(`/api/clocks/${id}`, { method: "DELETE" });
        if (!res.ok) throw new Error("Failed to remove clock");
        clockEl.remove();
        updateWorldClocksEmptyState();
      } catch (err) {
        alert(err.message);
      }
    });
  }

  function formatDay(dateStr) {
    const date = new Date(dateStr + "T12:00:00");
    return date.toLocaleDateString("en-GB", { weekday: "short" });
  }

  function showSkeleton(el) {
    el.innerHTML = '<div class="skeleton-block"></div>';
  }

  async function loadNews(options = {}) {
    const forceRefresh = Boolean(options.forceRefresh);
    const background = Boolean(options.background);
    setRefreshLoading(newsRefresh, true);
    if (!background) showSkeleton(newsContent);
    try {
      const res = forceRefresh
        ? await fetch("/api/news/refresh", { method: "POST" })
        : await fetch("/api/news");
      if (!res.ok) throw new Error("Failed to load news");
      const data = await res.json();

      function renderList(items) {
        if (!items || !items.length) {
          return '<p class="empty-msg">No headlines available.</p>';
        }
        return `<ul class="news-list">${items
          .map((item) => {
            const thumb = item.thumbnail
              ? `<img class="news-thumb" src="${escapeAttr(item.thumbnail)}" alt="" loading="lazy">`
              : `<span class="news-thumb news-thumb-placeholder" aria-hidden="true">
                  <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M4 6h16M4 10h16M4 14h10M4 18h8"/>
                  </svg>
                </span>`;
            return `
              <li class="news-item">
                <a class="news-item-link" href="${escapeAttr(item.link)}" target="_blank" rel="noopener noreferrer">
                  ${thumb}
                  <span class="news-item-text">
                    <span class="news-item-title">${escapeHtml(item.title)}</span>
                    <span class="news-item-source">bbc.co.uk</span>
                  </span>
                </a>
              </li>`;
          })
          .join("")}</ul>`;
      }

      newsContent.innerHTML = `
        <div class="news-columns news-columns-stacked">
          <div class="news-section">
            <h3>UK</h3>
            ${renderList(data.uk)}
          </div>
          <div class="news-section">
            <h3>World</h3>
            ${renderList(data.world)}
          </div>
        </div>
      `;
    } catch (err) {
      if (!background) {
        newsContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
      }
    } finally {
      setRefreshLoading(newsRefresh, false);
    }
  }

  function formatDocDate(iso) {
    if (!iso) return "";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleDateString("en-GB", { day: "numeric", month: "short" });
  }

  async function loadDocWatch(options, config) {
    const forceRefresh = Boolean(options.forceRefresh);
    const background = Boolean(options.background);
    setRefreshLoading(config.button, true);
    if (!background) showSkeleton(config.content);
    try {
      const res = forceRefresh
        ? await fetch(config.refreshEndpoint, { method: "POST" })
        : await fetch(config.getEndpoint);
      if (!res.ok) throw new Error(config.errorMessage);
      const data = await res.json();
      const items = data.items || [];
      const days = data.window_days || 14;

      if (!items.length) {
        config.content.innerHTML = `
          <p class="empty-msg">No ${escapeHtml(config.emptyName)} in the last ${days} days.</p>
        `;
        return;
      }

      config.content.innerHTML = `
        <p class="docs-intro">Updated in the last ${days} days</p>
        <ul class="news-list">
          ${items
            .map((item) => {
              const date = formatDocDate(item.published);
              const topics = (item.topics || [])
                .map((topic) => `<span class="docs-topic">${escapeHtml(topic)}</span>`)
                .join("");
              const meta = [item.source, date].filter(Boolean).join(" · ");
              return `
                <li class="news-item">
                  <a class="news-item-link" href="${escapeAttr(item.link)}" target="_blank" rel="noopener noreferrer">
                    <span class="news-thumb news-thumb-placeholder" aria-hidden="true">
                      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M8 7V5a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-3"/>
                        <path d="M5 7h9a2 2 0 0 1 2 2v12H7a2 2 0 0 1-2-2V7z"/>
                        <path d="M9 11h5M9 15h3"/>
                      </svg>
                    </span>
                    <span class="news-item-text">
                      <span class="news-item-title">${escapeHtml(item.title)}</span>
                      <span class="news-item-source docs-item-meta">
                        ${topics}
                        <span>${escapeHtml(meta)}</span>
                      </span>
                    </span>
                  </a>
                </li>`;
            })
            .join("")}
        </ul>
      `;
    } catch (err) {
      if (!background) {
        config.content.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
      }
    } finally {
      setRefreshLoading(config.button, false);
    }
  }

  function loadNicDocs(options = {}) {
    return loadDocWatch(options, {
      content: nicDocsContent,
      button: nicDocsRefresh,
      getEndpoint: "/api/nic-docs",
      refreshEndpoint: "/api/nic-docs/refresh",
      errorMessage: "Failed to load NIC documents",
      emptyName: "Pollara or Vulcano documents",
    });
  }

  function loadAmdNews(options = {}) {
    return loadDocWatch(options, {
      content: amdNewsContent,
      button: amdNewsRefresh,
      getEndpoint: "/api/amd-news",
      refreshEndpoint: "/api/amd-news/refresh",
      errorMessage: "Failed to load AMD documents",
      emptyName: "AMD documents",
    });
  }

  function isAnalysisActive(status) {
    return status === "STARTING" || status === "CREATING" || status === "RUNNING";
  }

  function stopAnalysisPoll() {
    clearTimeout(analysisPollTimer);
    analysisPollTimer = null;
  }

  function scheduleAnalysisPoll() {
    stopAnalysisPoll();
    analysisPollTimer = setTimeout(() => {
      loadSearchAnalysis({ background: true });
    }, 30000);
  }

  function analysisStatusLabel(status) {
    if (status === "STARTING" || status === "CREATING") return "Starting";
    if (status === "RUNNING") return "Searching";
    if (status === "FINISHED") return "Ready";
    if (status === "ERROR") return "Error";
    if (status === "CANCELLED") return "Cancelled";
    if (status === "EXPIRED") return "Expired";
    return status || "Idle";
  }

  function analysisItems(data) {
    if (Array.isArray(data && data.items)) return data.items;
    if (data && data.status) return [data];
    return [];
  }

  function formatAnalysisExpiry(iso) {
    if (!iso) return "";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleString("en-GB", {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function setAnalysisFormBusy(busy) {
    analysisBusy = busy;
    const atLimit = searchAnalysisSubmit && searchAnalysisSubmit.dataset.atLimit === "1";
    if (searchAnalysisSubmit) searchAnalysisSubmit.disabled = Boolean(busy && atLimit) || atLimit;
  }

  function renderAnalysisRow(item, configured) {
    const status = item.status || "";
    const active = isAnalysisActive(status);
    const statusClass = active ? "is-running" : status === "FINISHED" ? "is-done" : "is-error";
    const topic = item.follow_up || item.query || "Search";
    const cursorUrl =
      item.url || (item.agent_id ? `https://cursor.com/agents/${item.agent_id}` : "");
    const expiry = formatAnalysisExpiry(item.expires_at);
    const itemId = escapeAttr(item.id || "");

    let body = "";
    if (status === "STARTING" || status === "CREATING") {
      body = '<p class="empty-msg">Provisioning. Next check in 30 seconds.</p>';
    } else if (status === "RUNNING") {
      body = '<p class="empty-msg">Searching the web. Next check in 30 seconds.</p>';
    } else if (item.error && status !== "FINISHED") {
      body = `<p class="error-msg">${escapeHtml(item.error)}</p>`;
    }

    const reviewLink = cursorUrl
      ? `<a class="analysis-agent-link" href="${escapeAttr(cursorUrl)}" target="_blank" rel="noopener noreferrer">Review in Cursor</a>`
      : `<span class="analysis-topic"><strong>${escapeHtml(topic)}</strong></span>`;

    const actions = active
      ? ""
      : `<div class="analysis-actions">
          ${
            item.query
              ? `<button type="button" class="btn-text" data-analysis-rerun="${itemId}">Re-run</button>`
              : ""
          }
          <button type="button" class="btn-text analysis-delete" data-analysis-delete="${itemId}">Delete</button>
        </div>`;

    const followUp =
      configured && status === "FINISHED"
        ? `<form class="analysis-form analysis-follow-up" data-analysis-follow="${itemId}">
            <input type="text" maxlength="2000" placeholder="Ask a follow-up..." required aria-label="Follow-up for ${escapeAttr(topic)}">
            <button type="submit" class="btn-primary">Follow up</button>
          </form>`
        : "";

    return `
      <li class="analysis-row" data-id="${itemId}">
        <div class="analysis-row-head">
          <span class="analysis-status-label ${statusClass}">${escapeHtml(analysisStatusLabel(status))}</span>
          ${reviewLink}
          <span class="analysis-topic">${escapeHtml(item.query || topic)}</span>
          ${actions}
        </div>
        ${expiry ? `<p class="analysis-expiry">Expires ${escapeHtml(expiry)}</p>` : ""}
        ${body}
        ${followUp}
      </li>`;
  }

  function renderSearchAnalysis(data) {
    if (!searchAnalysisContent) return;
    const configured = Boolean(data && data.configured);
    const items = analysisItems(data);
    const maxItems = Number(data && data.max) || 10;
    const atLimit = items.length >= maxItems;

    if (searchAnalysisSubmit) {
      searchAnalysisSubmit.dataset.atLimit = atLimit ? "1" : "0";
      searchAnalysisSubmit.disabled = atLimit;
    }

    if (!configured && !items.length) {
      searchAnalysisContent.innerHTML = `
        <p class="empty-msg">
          Add a Cursor API key to enable this widget. Create a key in the
          <a href="https://cursor.com/dashboard/api" target="_blank" rel="noopener noreferrer">Cursor dashboard</a>,
          then set <code>CURSOR_API_KEY</code> or save it in <code>db/cursor_api_key.txt</code>.
        </p>`;
      return;
    }

    if (!items.length) {
      searchAnalysisContent.innerHTML =
        '<p class="empty-msg">Ask a Cursor cloud agent to search the web and brief you.</p>';
      return;
    }

    const limitNote = atLimit
      ? `<p class="empty-msg">Limit of ${maxItems} searches reached. Delete one to start another.</p>`
      : "";

    searchAnalysisContent.innerHTML = `
      <ul class="analysis-list">
        ${items.map((item) => renderAnalysisRow(item, configured)).join("")}
      </ul>
      ${limitNote}
    `;

    searchAnalysisContent.querySelectorAll("[data-analysis-follow]").forEach((form) => {
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        const input = form.querySelector("input");
        const itemId = form.getAttribute("data-analysis-follow");
        submitSearchAnalysis(`/api/search-analysis/${itemId}/follow-up`, {
          prompt: (input && input.value.trim()) || "",
        });
      });
    });

    searchAnalysisContent.querySelectorAll("[data-analysis-rerun]").forEach((button) => {
      button.addEventListener("click", () => {
        const itemId = button.getAttribute("data-analysis-rerun");
        submitSearchAnalysis(`/api/search-analysis/${itemId}/rerun`, {});
      });
    });

    searchAnalysisContent.querySelectorAll("[data-analysis-delete]").forEach((button) => {
      button.addEventListener("click", () => {
        const itemId = button.getAttribute("data-analysis-delete");
        const row = button.closest(".analysis-row");
        const label = (row && row.querySelector(".analysis-topic") && row.querySelector(".analysis-topic").textContent) || "this search";
        deleteSearchAnalysis(itemId, label);
      });
    });
  }

  async function loadSearchAnalysis(options = {}) {
    if (!searchAnalysisContent) return;
    const background = Boolean(options.background);
    setRefreshLoading(searchAnalysisRefresh, true);
    try {
      const res = await fetch("/api/search-analysis");
      const data = await res.json();
      if (!res.ok && !analysisItems(data).length) {
        throw new Error(data.error || "Failed to load search analysis");
      }
      renderSearchAnalysis(data);
      if (analysisItems(data).some((item) => isAnalysisActive(item.status))) {
        scheduleAnalysisPoll();
      } else {
        stopAnalysisPoll();
      }
    } catch (err) {
      stopAnalysisPoll();
      if (!background) {
        searchAnalysisContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
      }
    } finally {
      setRefreshLoading(searchAnalysisRefresh, false);
    }
  }

  async function submitSearchAnalysis(endpoint, body) {
    const isRerun = endpoint.endsWith("/rerun");
    const value = (body.query || body.prompt || "").trim();
    if (!isRerun && value.length < 3) return;

    try {
      const res = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to start analysis");
      renderSearchAnalysis(data);
      if (analysisItems(data).some((item) => isAnalysisActive(item.status))) {
        scheduleAnalysisPoll();
      }
      if (searchAnalysisQuery && endpoint === "/api/search-analysis") {
        searchAnalysisQuery.value = "";
      }
    } catch (err) {
      alert(err.message);
    }
  }

  async function deleteSearchAnalysis(itemId, query) {
    const label = (query || "this search").trim() || "this search";
    if (!confirm(`Delete ${label}?`)) return;
    try {
      const res = await fetch(`/api/search-analysis/${encodeURIComponent(itemId)}`, {
        method: "DELETE",
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to delete search");
      renderSearchAnalysis(data);
      if (analysisItems(data).some((item) => isAnalysisActive(item.status))) {
        scheduleAnalysisPoll();
      } else {
        stopAnalysisPoll();
      }
    } catch (err) {
      alert(err.message);
    }
  }

  function bindSearchAnalysisForm() {
    if (!searchAnalysisForm) return;
    searchAnalysisForm.addEventListener("submit", (event) => {
      event.preventDefault();
      const query = (searchAnalysisQuery && searchAnalysisQuery.value.trim()) || "";
      submitSearchAnalysis("/api/search-analysis", { query });
    });
  }

  function renderHistoryList(events, limit) {
    if (!events || !events.length) {
      return '<p class="empty-msg">No events for this section.</p>';
    }
    return `<ul class="history-list">
      ${events
        .slice(0, limit)
        .map((event) => {
          const text = event.link
            ? `<a href="${escapeAttr(event.link)}" target="_blank" rel="noopener noreferrer">${escapeHtml(event.text)}</a>`
            : escapeHtml(event.text);
          return `<li><span class="history-year">${event.year}</span><span class="history-text">${text}</span></li>`;
        })
        .join("")}
    </ul>`;
  }

  async function loadHistory(options = {}) {
    const forceRefresh = Boolean(options.forceRefresh);
    const background = Boolean(options.background);
    setRefreshLoading(historyRefresh, true);
    if (!background) showSkeleton(historyContent);
    try {
      const res = forceRefresh
        ? await fetch("/api/history/refresh", { method: "POST" })
        : await fetch("/api/history");
      if (!res.ok) throw new Error("Failed to load history");
      const data = await res.json();
      const ukEvents = data.uk || [];
      const worldEvents = data.world || [];

      if (!ukEvents.length && !worldEvents.length) {
        historyContent.innerHTML = '<p class="empty-msg">No historical events cached yet.</p>';
        return;
      }

      const dateLabel = formatHistoryDate(data.event_date);
      const cacheLabel = data.fetched_at
        ? ` · updated ${formatCacheTime(data.fetched_at)}`
        : " · Wikipedia";
      historyContent.innerHTML = `
        <p class="history-meta">${dateLabel}${escapeHtml(cacheLabel)}</p>
        <div class="history-columns">
          <div class="history-section">
            <h3>UK</h3>
            ${renderHistoryList(ukEvents, 8)}
          </div>
          <div class="history-section">
            <h3>World</h3>
            ${renderHistoryList(worldEvents, 8)}
          </div>
        </div>
      `;
    } catch (err) {
      if (!background) {
        historyContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
      }
    } finally {
      setRefreshLoading(historyRefresh, false);
    }
  }

  function formatRugbyDate(dateStr) {
    if (!dateStr) return "";
    const date = new Date(dateStr + "T12:00:00");
    return date.toLocaleDateString("en-GB", { day: "numeric", month: "short" });
  }

  function formatDiff(value) {
    const n = Number(value) || 0;
    if (n > 0) return `+${n}`;
    return String(n);
  }

  function renderRugbyResults(results) {
    if (!results.length) {
      return '<p class="empty-msg">No recent results.</p>';
    }
    return `<ul class="rugby-results">${results
      .map((match) => {
        const homeWin = match.home_score > match.away_score;
        const awayWin = match.away_score > match.home_score;
        const competition = match.competition
          ? `<span class="rugby-competition">${escapeHtml(match.competition)}</span>`
          : "";
        return `
          <li class="rugby-result">
            <span class="rugby-result-date">
              <span>${escapeHtml(formatRugbyDate(match.date))}</span>
              ${competition}
            </span>
            <span class="rugby-result-teams">
              <span class="rugby-team ${homeWin ? "is-winner" : ""}">${escapeHtml(match.home)}</span>
              <span class="rugby-score">${match.home_score}&nbsp;&ndash;&nbsp;${match.away_score}</span>
              <span class="rugby-team ${awayWin ? "is-winner" : ""}">${escapeHtml(match.away)}</span>
            </span>
          </li>`;
      })
      .join("")}</ul>`;
  }

  function renderRugbyFixtures(fixtures) {
    if (!fixtures.length) {
      return '<p class="empty-msg">No upcoming fixtures.</p>';
    }
    return `<ul class="rugby-results">${fixtures
      .map((match) => {
        const kickoff = match.kickoff || "TBC";
        const competition = match.competition
          ? `<span class="rugby-competition">${escapeHtml(match.competition)}</span>`
          : "";
        return `
          <li class="rugby-result rugby-fixture">
            <span class="rugby-result-date">
              <span>${escapeHtml(formatRugbyDate(match.date))}</span>
              <span class="rugby-kickoff">${escapeHtml(kickoff)}</span>
              ${competition}
            </span>
            <span class="rugby-result-teams">
              <span class="rugby-team">${escapeHtml(match.home)}</span>
              <span class="rugby-score rugby-vs">v</span>
              <span class="rugby-team">${escapeHtml(match.away)}</span>
            </span>
          </li>`;
      })
      .join("")}</ul>`;
  }

  function renderRugbyStandings(standings) {
    if (!standings.length) {
      return '<p class="empty-msg">Standings unavailable.</p>';
    }
    return `<div class="rugby-table-wrap">
      <table class="rugby-table">
        <thead>
          <tr>
            <th scope="col">#</th>
            <th scope="col">Team</th>
            <th scope="col">P</th>
            <th scope="col">W</th>
            <th scope="col">D</th>
            <th scope="col">L</th>
            <th scope="col">PD</th>
            <th scope="col">Pts</th>
          </tr>
        </thead>
        <tbody>
          ${standings
            .map(
              (row) => `
            <tr>
              <td>${row.rank}</td>
              <td class="rugby-team-cell">${escapeHtml(row.team)}</td>
              <td>${row.played}</td>
              <td>${row.won}</td>
              <td>${row.drawn}</td>
              <td>${row.lost}</td>
              <td>${escapeHtml(formatDiff(row.diff))}</td>
              <td class="rugby-pts">${row.points}</td>
            </tr>`
            )
            .join("")}
        </tbody>
      </table>
    </div>`;
  }

  async function loadRugby(options = {}) {
    if (!rugbyContent) return;
    const forceRefresh = Boolean(options.forceRefresh);
    const background = Boolean(options.background);

    if (rugbyRefresh) {
      rugbyRefresh.disabled = true;
      rugbyRefresh.classList.add("is-loading");
    }
    if (!background) showSkeleton(rugbyContent);

    try {
      const res = forceRefresh
        ? await fetch("/api/rugby/refresh", { method: "POST" })
        : await fetch("/api/rugby");
      const data = await res.json();
      if (!res.ok || data.error) {
        throw new Error(data.error || "Failed to load Premiership Rugby");
      }

      const seasonLabel = data.season_label || "";
      const cacheLabel = data.fetched_at
        ? ` · updated ${formatCacheTime(data.fetched_at)}`
        : "";

      rugbyContent.innerHTML = `
        <p class="rugby-meta">${escapeHtml(seasonLabel)} season · ESPN${escapeHtml(cacheLabel)}</p>
        <div class="rugby-sections">
          <div class="rugby-section">
            <h3>Next games</h3>
            ${renderRugbyFixtures(data.fixtures || [])}
          </div>
          <div class="rugby-section">
            <h3>Latest results</h3>
            ${renderRugbyResults(data.results || [])}
          </div>
          <div class="rugby-section">
            <h3>Table</h3>
            ${renderRugbyStandings(data.standings || [])}
          </div>
        </div>
      `;
    } catch (err) {
      if (!background) {
        rugbyContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
      }
    } finally {
      if (rugbyRefresh) {
        rugbyRefresh.disabled = false;
        rugbyRefresh.classList.remove("is-loading");
      }
    }
  }

  async function loadInternationalRugby(options = {}) {
    if (!internationalRugbyContent) return;
    const forceRefresh = Boolean(options.forceRefresh);
    const background = Boolean(options.background);

    if (internationalRugbyRefresh) {
      internationalRugbyRefresh.disabled = true;
      internationalRugbyRefresh.classList.add("is-loading");
    }
    if (!background) showSkeleton(internationalRugbyContent);

    try {
      const res = forceRefresh
        ? await fetch("/api/international-rugby/refresh", { method: "POST" })
        : await fetch("/api/international-rugby");
      const data = await res.json();
      if (!res.ok || data.error) {
        throw new Error(data.error || "Failed to load International Rugby");
      }

      const cacheLabel = data.fetched_at
        ? `updated ${formatCacheTime(data.fetched_at)}`
        : "ESPN";

      internationalRugbyContent.innerHTML = `
        <p class="rugby-meta">Tests &amp; tournaments · ESPN · ${escapeHtml(cacheLabel)}</p>
        <div class="rugby-sections">
          <div class="rugby-section">
            <h3>Next 10 matches</h3>
            ${renderRugbyFixtures(data.fixtures || [])}
          </div>
          <div class="rugby-section">
            <h3>Last 10 results</h3>
            ${renderRugbyResults(data.results || [])}
          </div>
        </div>
      `;
    } catch (err) {
      if (!background) {
        internationalRugbyContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
      }
    } finally {
      if (internationalRugbyRefresh) {
        internationalRugbyRefresh.disabled = false;
        internationalRugbyRefresh.classList.remove("is-loading");
      }
    }
  }

  function formatCacheTime(iso) {
    try {
      const date = new Date(iso);
      if (Number.isNaN(date.getTime())) return "";
      return date.toLocaleString("en-GB", {
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      });
    } catch (err) {
      return "";
    }
  }

  function setRefreshLoading(button, loading) {
    if (!button) return;
    button.disabled = loading;
    button.classList.toggle("is-loading", loading);
  }

  function startSectionInterval(loader, fn) {
    clearInterval(sectionTimers[loader]);
    const ms = SECTION_INTERVALS_MS[loader];
    if (!ms) return;
    sectionTimers[loader] = setInterval(() => {
      // Office temp is polled by the server. The page only re-reads saved history.
      const forceRefresh = loader !== "office-temp";
      fn({ forceRefresh, background: true });
    }, ms);
  }

  function loadSection(loader, options = {}) {
    if (loader === "weather") return loadWeather(options);
    if (loader === "news") return loadNews(options);
    if (loader === "nic-docs") return loadNicDocs(options);
    if (loader === "amd-news") return loadAmdNews(options);
    if (loader === "history") return loadHistory(options);
    if (loader === "rugby") return loadRugby(options);
    if (loader === "international-rugby") return loadInternationalRugby(options);
    if (loader === "office-temp") return loadOfficeTemp(options);
    if (loader === "bing") return loadBingPhoto(options);
    if (loader === "nasa") return loadNasaPhoto(options);
    if (loader === "links") return loadLinks(options);
    if (loader === "stocks") return loadStockQuotes(options);
    if (loader === "search-analysis") return loadSearchAnalysis(options);
    return Promise.resolve();
  }

  function expandCard(card) {
    if (!card) return;
    card.classList.remove("is-collapsed");
    const btn = card.querySelector(".card-collapse-btn");
    if (btn) btn.setAttribute("aria-expanded", "true");
  }

  function ensureCardLoaded(card) {
    if (!card) return;
    const loader = card.dataset.loader;
    if (!loader) return;

    if (card.dataset.loaded !== "1") {
      card.dataset.loaded = "1";
      loadSection(loader);
      startSectionInterval(loader, (opts) => loadSection(loader, opts));
    }
  }

  function bindCollapsibleCards() {
    document.querySelectorAll("[data-collapsible]").forEach((card) => {
      const btn = card.querySelector(".card-collapse-btn");
      if (!btn) return;

      btn.addEventListener("click", () => {
        const willExpand = card.classList.contains("is-collapsed");
        card.classList.toggle("is-collapsed", !willExpand);
        btn.setAttribute("aria-expanded", willExpand ? "true" : "false");
        if (willExpand) {
          ensureCardLoaded(card);
          if (card.id === "office-temp-card" && officeTempData) {
            requestAnimationFrame(() => drawOfficeCharts());
          }
        }
      });
    });
  }

  function bindSectionRefresh(button, cardId, loader) {
    if (!button) return;
    button.addEventListener("click", () => {
      const card = document.getElementById(cardId);
      if (card) {
        expandCard(card);
        if (card.dataset.loaded !== "1") {
          card.dataset.loaded = "1";
          startSectionInterval(loader, (opts) => loadSection(loader, opts));
        }
      }
      loadSection(loader, { forceRefresh: true });
    });
  }

  const OFFICE_DAY_MS = 24 * 60 * 60 * 1000;
  const OFFICE_WEEK_MS = 7 * OFFICE_DAY_MS;

  function formatOfficeWhen(iso) {
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "";
    return date.toLocaleString("en-GB", {
      day: "numeric",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    });
  }

  function officeChartMarkup() {
    return `
      <p class="office-temp-reading" id="office-temp-reading">--.-°C</p>
      <p class="office-temp-meta" id="office-temp-meta">Loading saved readings…</p>
      <div class="office-temp-chart">
        <h3>Last 24 hours</h3>
        <div class="office-temp-chart-window">
          <canvas id="office-temp-day" data-tone="day" aria-label="Office temperature, last 24 hours"></canvas>
        </div>
      </div>
      <div class="office-temp-chart">
        <h3>Last 7 days</h3>
        <div class="office-temp-chart-window">
          <canvas id="office-temp-week" data-tone="week" aria-label="Office temperature, last 7 days"></canvas>
        </div>
      </div>
    `;
  }

  function paintOfficeTemp(data) {
    officeTempData = data;
    if (!document.getElementById("office-temp-reading")) {
      officeTempContent.innerHTML = officeChartMarkup();
    }
    const reading = document.getElementById("office-temp-reading");
    const meta = document.getElementById("office-temp-meta");
    const latest = data.latest;
    const saved = latest && Number.isFinite(Number(latest.tempC))
      ? `Saved ${formatOfficeWhen(latest.recordedAt)}`
      : "No reading saved yet. The sensor is checked every 5 minutes.";
    if (latest && Number.isFinite(Number(latest.tempC))) {
      reading.textContent = `${Number(latest.tempC).toFixed(1)}°C`;
    } else {
      reading.textContent = "--.-°C";
    }
    meta.textContent = data.error ? `${saved} ${data.error}` : saved;
    meta.classList.toggle("is-error", Boolean(data.error));
    watchOfficeCharts();
    drawOfficeCharts();
  }

  function watchOfficeCharts() {
    if (typeof ResizeObserver === "undefined") return;
    if (!officeChartObserver) {
      officeChartObserver = new ResizeObserver(() => drawOfficeCharts());
    }
    document.querySelectorAll(".office-temp-chart-window").forEach((el) => {
      officeChartObserver.observe(el);
    });
  }

  function drawOfficeCharts(attempt = 0) {
    if (!officeTempData) return;
    const day = document.getElementById("office-temp-day");
    if (!day) return;
    const rect = day.getBoundingClientRect();
    if ((rect.width < 2 || rect.height < 2) && attempt < 10) {
      requestAnimationFrame(() => drawOfficeCharts(attempt + 1));
      return;
    }
    drawTempChart(day, officeTempData.day || [], OFFICE_DAY_MS);
    drawTempChart(
      document.getElementById("office-temp-week"),
      officeTempData.week || [],
      OFFICE_WEEK_MS
    );
  }

  function drawTempChart(canvas, points, windowMs) {
    if (!canvas) return;
    const ratio = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2) return;
    const ctx = canvas.getContext("2d");
    canvas.width = Math.round(rect.width * ratio);
    canvas.height = Math.round(rect.height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    const width = rect.width;
    const height = rect.height;
    ctx.clearRect(0, 0, width, height);

    const tone = canvas.dataset.tone === "week" ? "--up" : "--accent";
    const color =
      getComputedStyle(document.documentElement).getPropertyValue(tone).trim() || "#6366f1";
    const muted =
      getComputedStyle(document.documentElement).getPropertyValue("--text-muted").trim() || "#94a3b8";

    const parsed = (points || [])
      .map((point) => ({ t: new Date(point.t).getTime(), temp: Number(point.tempC) }))
      .filter((point) => Number.isFinite(point.t) && Number.isFinite(point.temp))
      .sort((a, b) => a.t - b.t);

    if (!parsed.length) {
      ctx.fillStyle = muted;
      ctx.font = "12px Inter, system-ui, sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText("No readings in this window yet", width / 2, height / 2);
      return;
    }

    const pad = { left: 38, right: 8, top: 12, bottom: 22 };
    const end = Date.now();
    const minX = Math.max(end - windowMs, parsed[0].t);
    const maxX = Math.max(end, parsed[parsed.length - 1].t);
    let minY = Math.min(...parsed.map((point) => point.temp));
    let maxY = Math.max(...parsed.map((point) => point.temp));
    if (maxY - minY < 0.8) {
      const mid = (maxY + minY) / 2;
      minY = mid - 0.4;
      maxY = mid + 0.4;
    } else {
      const padY = (maxY - minY) * 0.15;
      minY -= padY;
      maxY += padY;
    }

    const xOf = (t) => pad.left + ((t - minX) / (maxX - minX || 1)) * (width - pad.left - pad.right);
    const yOf = (value) =>
      pad.top + (1 - (value - minY) / (maxY - minY || 1)) * (height - pad.top - pad.bottom);

    ctx.font = "11px Inter, system-ui, sans-serif";
    ctx.textAlign = "right";
    ctx.textBaseline = "middle";
    ctx.lineWidth = 1;
    for (let i = 0; i <= 3; i += 1) {
      const value = minY + ((maxY - minY) * i) / 3;
      const y = yOf(value);
      ctx.strokeStyle = "rgba(148, 163, 184, 0.28)";
      ctx.beginPath();
      ctx.moveTo(pad.left, y);
      ctx.lineTo(width - pad.right, y);
      ctx.stroke();
      ctx.fillStyle = muted;
      ctx.fillText(value.toFixed(1), pad.left - 6, y);
    }

    const visible = parsed.filter((point) => point.t >= minX && point.t <= maxX);
    const series = visible.length ? visible : parsed;
    const coords = series.map((point) => ({ x: xOf(point.t), y: yOf(point.temp) }));
    const baseline = height - pad.bottom;
    const gradient = ctx.createLinearGradient(0, pad.top, 0, baseline);
    gradient.addColorStop(0, hexToRgba(color, 0.28));
    gradient.addColorStop(1, hexToRgba(color, 0));

    ctx.beginPath();
    ctx.moveTo(coords[0].x, baseline);
    coords.forEach((coord) => ctx.lineTo(coord.x, coord.y));
    ctx.lineTo(coords[coords.length - 1].x, baseline);
    ctx.closePath();
    ctx.fillStyle = gradient;
    ctx.fill();

    ctx.beginPath();
    coords.forEach((coord, index) => {
      if (index === 0) ctx.moveTo(coord.x, coord.y);
      else ctx.lineTo(coord.x, coord.y);
    });
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    ctx.stroke();

    if (coords.length <= 80) {
      coords.forEach((coord) => {
        ctx.beginPath();
        ctx.arc(coord.x, coord.y, 2.2, 0, Math.PI * 2);
        ctx.fillStyle = color;
        ctx.fill();
      });
    }

    ctx.fillStyle = muted;
    ctx.textAlign = "center";
    ctx.textBaseline = "top";
    const tickCount = 4;
    const dayWindow = windowMs > OFFICE_DAY_MS;
    for (let i = 0; i <= tickCount; i += 1) {
      const t = minX + ((maxX - minX) * i) / tickCount;
      const label = new Date(t).toLocaleString(
        "en-GB",
        dayWindow
          ? { weekday: "short", day: "numeric" }
          : { hour: "2-digit", minute: "2-digit" }
      );
      let x = xOf(t);
      if (i === 0) {
        ctx.textAlign = "left";
        x = pad.left;
      } else if (i === tickCount) {
        ctx.textAlign = "right";
        x = width - pad.right;
      } else {
        ctx.textAlign = "center";
      }
      ctx.fillText(label, x, baseline + 6);
    }
  }

  async function loadOfficeTemp(options = {}) {
    const forceRefresh = Boolean(options.forceRefresh);
    const background = Boolean(options.background);
    setRefreshLoading(officeTempRefresh, true);
    if (!background && !document.getElementById("office-temp-reading")) {
      showSkeleton(officeTempContent);
    }
    try {
      const res = forceRefresh
        ? await fetch("/api/office-temp/refresh", { method: "POST" })
        : await fetch("/api/office-temp");
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to load office temperature");
      paintOfficeTemp(data);
    } catch (err) {
      if (!background) {
        officeTempContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
      }
    } finally {
      setRefreshLoading(officeTempRefresh, false);
    }
  }

  function loadBingPhoto(options = {}) {
    return loadPhotoCard({
      getEndpoint: "/api/photo/bing",
      refreshEndpoint: "/api/photo/bing/refresh",
      content: bingContent,
      button: bingRefresh,
      sourceLabel: "bing.com",
      forceRefresh: Boolean(options.forceRefresh),
      background: Boolean(options.background),
    });
  }

  function loadNasaPhoto(options = {}) {
    return loadPhotoCard({
      getEndpoint: "/api/photo/nasa",
      refreshEndpoint: "/api/photo/nasa/refresh",
      content: nasaContent,
      button: nasaRefresh,
      sourceLabel: "nasa.gov",
      forceRefresh: Boolean(options.forceRefresh),
      background: Boolean(options.background),
    });
  }

  async function loadPhotoCard({
    getEndpoint,
    refreshEndpoint,
    content,
    button,
    sourceLabel,
    forceRefresh = false,
    background = false,
  }) {
    setRefreshLoading(button, true);
    if (!background) showSkeleton(content);

    try {
      const res = forceRefresh
        ? await fetch(refreshEndpoint, { method: "POST" })
        : await fetch(getEndpoint);
      const data = await res.json();
      if (!res.ok || data.error) {
        throw new Error(data.error || "Failed to load photo");
      }
      if (!data.url) throw new Error("No image available");
      await renderPhoto(content, data, sourceLabel);
    } catch (err) {
      if (!background) {
        content.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
      }
    } finally {
      setRefreshLoading(button, false);
    }
  }

  async function loadLinks(options = {}) {
    const background = Boolean(options.background);
    setRefreshLoading(linksRefresh, true);
    try {
      const res = await fetch("/api/links");
      if (!res.ok) throw new Error("Failed to load links");
      const data = await res.json();
      const links = data.links || [];
      linksList.innerHTML = "";
      links.forEach((link) => appendLink(link));
    } catch (err) {
      if (!background) alert(err.message);
    } finally {
      setRefreshLoading(linksRefresh, false);
    }
  }

  function renderPhoto(content, data, sourceLabel) {
    return new Promise((resolve) => {
      const img = new Image();
      img.alt = data.title || "Photo of the day";

      const done = () => resolve();

      img.onload = () => {
        const credit = data.copyright ? escapeHtml(data.copyright) : "";
        const source = data.link
          ? `<a href="${escapeAttr(data.link)}" target="_blank" rel="noopener noreferrer">${escapeHtml(sourceLabel)}</a>`
          : `<span>${escapeHtml(sourceLabel)}</span>`;
        content.innerHTML = `
          <figure class="photo-figure">
            <div class="photo-frame">${img.outerHTML}</div>
            <figcaption class="photo-caption">
              <span class="photo-caption-title">${escapeHtml(data.title || "")}</span>
              <span class="photo-caption-sub">
                <span>${credit}</span>
                ${source}
              </span>
            </figcaption>
          </figure>`;
        done();
      };

      img.onerror = () => {
        content.innerHTML = '<p class="error-msg">Could not load the image. Try again.</p>';
        done();
      };

      img.src = data.url;
    });
  }

  function formatHistoryDate(eventDate) {
    const [month, day] = eventDate.split("-").map(Number);
    const date = new Date(2000, month - 1, day);
    return date.toLocaleDateString("en-GB", { day: "numeric", month: "long" });
  }

  async function setDefaultLocation(location) {
    const res = await fetch("/api/location/default", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(location),
    });
    if (!res.ok) throw new Error("Failed to save location");
    return res.json();
  }

  async function searchLocations(query) {
    const res = await fetch(`/api/geocode?q=${encodeURIComponent(query)}`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.results || [];
  }

  function renderLocationResults(results) {
    locationResults.innerHTML = "";
    if (!results.length) {
      locationResults.hidden = true;
      return;
    }

    results.forEach((result) => {
      const li = document.createElement("li");
      li.textContent = result.name;
      li.tabIndex = 0;
      li.addEventListener("click", () => selectLocation(result));
      li.addEventListener("keydown", (e) => {
        if (e.key === "Enter") selectLocation(result);
      });
      locationResults.appendChild(li);
    });
    locationResults.hidden = false;
  }

  async function selectLocation(location) {
    currentLocation = location;
    selectedWeatherDate = null;
    weatherData = null;
    locationSearch.value = location.name;
    locationResults.hidden = true;
    weatherContent.dataset.lat = location.latitude;
    weatherContent.dataset.lon = location.longitude;
    weatherContent.dataset.name = location.name;

    const card = document.getElementById("weather-card");
    if (card) {
      expandCard(card);
      if (card.dataset.loaded !== "1") {
        card.dataset.loaded = "1";
        startSectionInterval("weather", (opts) => loadSection("weather", opts));
      }
    }
    loadWeather({ forceRefresh: true });
  }

  function bindLocationSearch() {
    locationSearch.addEventListener("input", () => {
      clearTimeout(searchTimeout);
      const query = locationSearch.value.trim();
      if (query.length < 2) {
        locationResults.hidden = true;
        return;
      }
      searchTimeout = setTimeout(async () => {
        const results = await searchLocations(query);
        renderLocationResults(results);
      }, 300);
    });

    document.addEventListener("click", (e) => {
      if (!locationSearch.contains(e.target) && !locationResults.contains(e.target)) {
        locationResults.hidden = true;
      }
    });
  }

  function bindLinks() {
    addLinkForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const title = document.getElementById("link-title").value.trim();
      const url = document.getElementById("link-url").value.trim();
      if (!title || !url) return;

      try {
        const res = await fetch("/api/links", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ title, url }),
        });
        if (!res.ok) throw new Error("Failed to add link");
        const link = await res.json();
        appendLink(link);
        addLinkForm.reset();
      } catch (err) {
        alert(err.message);
      }
    });

    linksList.addEventListener("click", async (e) => {
      const btn = e.target.closest(".delete-link");
      if (!btn) return;
      const li = btn.closest("li");
      const id = li.dataset.id;
      if (!confirm("Delete this link?")) return;

      try {
        const res = await fetch(`/api/links/${id}`, { method: "DELETE" });
        if (!res.ok) throw new Error("Failed to delete link");
        li.remove();
      } catch (err) {
        alert(err.message);
      }
    });
  }

  function appendLink(link) {
    const li = document.createElement("li");
    li.dataset.id = link.id;
    li.innerHTML = `
      <a href="${escapeAttr(link.url)}" target="_blank" rel="noopener noreferrer">
        <span class="link-title">${escapeHtml(link.title)}</span>
        <span class="link-url">${escapeHtml(link.url)}</span>
      </a>
      <button type="button" class="delete-link" aria-label="Delete ${escapeAttr(link.title)}">&times;</button>
    `;
    linksList.appendChild(li);
  }

  function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str;
    return div.innerHTML;
  }

  function escapeAttr(str) {
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  const CURRENCY_SYMBOLS = {
    USD: "$",
    CAD: "$",
    AUD: "$",
    GBP: "£",
    GBp: "p",
    EUR: "€",
    JPY: "¥",
    CNY: "¥",
    HKD: "$",
    INR: "₹",
  };

  function currencyPrefix(currency) {
    if (!currency) return "";
    return CURRENCY_SYMBOLS[currency] || "";
  }

  function formatPrice(value, currency) {
    if (value === null || value === undefined || Number.isNaN(value)) return "--";
    const decimals = Math.abs(value) >= 1000 ? 0 : 2;
    const num = value.toLocaleString("en-GB", {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    });
    const prefix = currencyPrefix(currency);
    return prefix && prefix !== "p" ? `${prefix}${num}` : `${num}${prefix === "p" ? "p" : ""}`;
  }

  function formatChange(change, changePercent) {
    if (change === null || change === undefined || Number.isNaN(change)) return "--";
    const sign = change > 0 ? "+" : "";
    const pct =
      changePercent !== null && changePercent !== undefined
        ? ` (${sign}${changePercent.toFixed(2)}%)`
        : "";
    return `${sign}${change.toFixed(2)}${pct}`;
  }

  function changeDirClass(change) {
    if (change === null || change === undefined || Number.isNaN(change)) return "";
    if (change > 0) return "is-up";
    if (change < 0) return "is-down";
    return "";
  }

  function updateStockAddButton() {
    if (!stockAddBtn || !stocksList) return;
    const count = stocksList.querySelectorAll(".stock-ticker").length;
    stockAddBtn.disabled = count >= maxStocks;
    stockAddBtn.title = count >= maxStocks ? `Maximum of ${maxStocks} stocks` : "Add stock";
  }

  function updateStocksEmptyState() {
    if (!stocksList) return;
    const hasStocks = stocksList.querySelector(".stock-ticker");
    let emptyEl = stocksList.querySelector(".stocks-empty");
    if (!hasStocks) {
      if (!emptyEl) {
        emptyEl = document.createElement("p");
        emptyEl.className = "stocks-empty";
        emptyEl.textContent = "Add stocks to track them here";
        stocksList.appendChild(emptyEl);
      }
    } else if (emptyEl) {
      emptyEl.remove();
    }
    updateStockAddButton();
  }

  function applyQuoteToTicker(el, quote) {
    const priceEl = el.querySelector(".stock-price");
    const changeEl = el.querySelector(".stock-change");
    if (!quote || quote.error || quote.price === null || quote.price === undefined) {
      priceEl.textContent = "n/a";
      changeEl.textContent = "";
      changeEl.className = "stock-change";
      return;
    }
    priceEl.textContent = formatPrice(quote.price, quote.currency);
    changeEl.textContent = formatChange(quote.change, quote.change_percent);
    changeEl.className = `stock-change ${changeDirClass(quote.change)}`;
    if (quote.name && (!el.dataset.name || el.dataset.name === el.dataset.symbol)) {
      el.dataset.name = quote.name;
    }
  }

  async function loadStockQuotes(options = {}) {
    const forceRefresh = Boolean(options.forceRefresh);
    const tickers = Array.from(stocksList.querySelectorAll(".stock-ticker"));
    if (!tickers.length) return;
    const symbols = tickers.map((t) => t.dataset.symbol);
    setRefreshLoading(stocksRefresh, true);

    try {
      let res;
      if (forceRefresh) {
        res = await fetch("/api/stocks/quotes/refresh", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ symbols }),
        });
      } else {
        res = await fetch(
          `/api/stocks/quotes?symbols=${encodeURIComponent(symbols.join(","))}`
        );
      }
      if (!res.ok) return;
      const data = await res.json();
      const bySymbol = {};
      (data.quotes || []).forEach((q) => {
        if (q && q.symbol) bySymbol[q.symbol.toUpperCase()] = q;
      });
      tickers.forEach((t) => applyQuoteToTicker(t, bySymbol[t.dataset.symbol.toUpperCase()]));
      stocksCarousel?.refresh();
    } catch (err) {
      /* silent: quotes refresh again on the next tick */
    } finally {
      setRefreshLoading(stocksRefresh, false);
    }
  }

  function appendStockTicker(stock) {
    const emptyEl = stocksList.querySelector(".stocks-empty");
    if (emptyEl) emptyEl.remove();

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "stock-ticker";
    btn.dataset.id = stock.id;
    btn.dataset.symbol = stock.symbol;
    btn.dataset.name = stock.name || stock.symbol;
    btn.innerHTML = `
      <span class="stock-remove" role="button" tabindex="0" aria-label="Remove ${escapeAttr(stock.symbol)}">&times;</span>
      <span class="stock-symbol">${escapeHtml(stock.symbol)}</span>
      <span class="stock-price">--</span>
      <span class="stock-change">--</span>
    `;
    const track = stocksCarousel?.track || stocksList;
    track.appendChild(btn);
    updateStockAddButton();
    loadStockQuotes();
  }

  function showStockAddPanel() {
    if (stockAddBtn.disabled) return;
    hideClockAddPanel();
    stocksCarousel?.stop();
    stockAddPanel.hidden = false;
    stockAddBtn.hidden = true;
    stockSearch.value = "";
    stockResults.hidden = true;
    stocksBar?.classList.add("is-add-open");
    stockSearch.focus();
  }

  function hideStockAddPanel() {
    stockAddPanel.hidden = true;
    stockAddBtn.hidden = false;
    stockSearch.value = "";
    stockResults.hidden = true;
    stocksBar?.classList.remove("is-add-open");
    stocksCarousel?.start();
  }

  async function searchStocks(query) {
    const res = await fetch(`/api/stocks/search?q=${encodeURIComponent(query)}`);
    if (!res.ok) return [];
    const data = await res.json();
    return data.results || [];
  }

  function renderStockResults(results) {
    stockResults.innerHTML = "";
    if (!results.length) {
      stockResults.hidden = true;
      return;
    }
    results.forEach((result) => {
      const li = document.createElement("li");
      li.tabIndex = 0;
      li.innerHTML = `
        <span class="stock-result-symbol">${escapeHtml(result.symbol)}</span>
        <span class="stock-result-name">${escapeHtml(result.name)}${result.exchange ? " · " + escapeHtml(result.exchange) : ""}</span>
      `;
      li.addEventListener("click", () => addStock(result));
      li.addEventListener("keydown", (e) => {
        if (e.key === "Enter") addStock(result);
      });
      stockResults.appendChild(li);
    });
    stockResults.hidden = false;
  }

  async function addStock(result) {
    hideStockAddPanel();
    try {
      const res = await fetch("/api/stocks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ symbol: result.symbol, name: result.name }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to add stock");
      appendStockTicker(data);
    } catch (err) {
      alert(err.message);
    }
  }

  function bindStocks() {
    if (!stocksList || !stockAddBtn) return;

    updateStocksEmptyState();
    loadStockQuotes();
    startSectionInterval("stocks", (opts) => loadStockQuotes(opts));
    if (stocksRefresh) {
      stocksRefresh.addEventListener("click", () => {
        loadStockQuotes({ forceRefresh: true });
      });
    }
    stocksCarousel = bindCarouselMarquee(stocksList, {
      trackClass: "stocks-track",
      itemSelector: ".stock-ticker",
    });

    stockAddBtn.addEventListener("click", showStockAddPanel);
    stockAddCancel.addEventListener("click", hideStockAddPanel);

    stockSearch.addEventListener("input", () => {
      clearTimeout(stockSearchTimeout);
      const query = stockSearch.value.trim();
      if (query.length < 1) {
        stockResults.hidden = true;
        return;
      }
      stockSearchTimeout = setTimeout(async () => {
        const results = await searchStocks(query);
        renderStockResults(results);
      }, 300);
    });

    document.addEventListener("click", (e) => {
      if (
        stockAddPanel.hidden ||
        stockAddPanel.contains(e.target) ||
        stockAddBtn.contains(e.target)
      ) {
        return;
      }
      hideStockAddPanel();
    });

    stocksList.addEventListener("click", async (e) => {
      const removeBtn = e.target.closest(".stock-remove");
      const ticker = e.target.closest(".stock-ticker");
      if (!ticker) return;

      if (removeBtn) {
        e.stopPropagation();
        if (!confirm(`Remove ${ticker.dataset.symbol}?`)) return;
        try {
          const res = await fetch(`/api/stocks/${ticker.dataset.id}`, { method: "DELETE" });
          if (!res.ok) throw new Error("Failed to remove stock");
          ticker.remove();
          updateStocksEmptyState();
        } catch (err) {
          alert(err.message);
        }
        return;
      }

      openStockModal(ticker.dataset.symbol, ticker.dataset.name);
    });
  }

  function openStockModal(symbol, name) {
    activeStock = { symbol, name };
    activeRange = "1d";
    document.getElementById("stock-modal-symbol").textContent = symbol;
    document.getElementById("stock-modal-name").textContent = name || "";
    document.getElementById("stock-modal-price").textContent = "--";
    const changeEl = document.getElementById("stock-modal-change");
    changeEl.textContent = "";
    changeEl.className = "stock-modal-change";

    stockModal.querySelectorAll(".range-tab").forEach((tab) => {
      tab.classList.toggle("is-active", tab.dataset.range === activeRange);
    });

    stockModal.hidden = false;
    document.body.style.overflow = "hidden";
    loadStockHistory();
  }

  function closeStockModal() {
    stockModal.hidden = true;
    document.body.style.overflow = "";
    activeStock = null;
    currentChart = null;
    stockChartTooltip.hidden = true;
  }

  async function loadStockHistory() {
    if (!activeStock) return;
    const { symbol } = activeStock;
    const range = activeRange;
    currentChart = null;
    stockChartTooltip.hidden = true;
    stockChartStatus.textContent = "Loading…";
    clearCanvas();

    try {
      const res = await fetch(
        `/api/stocks/history?symbol=${encodeURIComponent(symbol)}&range=${range}`
      );
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Failed to load chart");
      if (activeStock.symbol !== symbol || activeRange !== range) return;

      const priceEl = document.getElementById("stock-modal-price");
      const changeEl = document.getElementById("stock-modal-change");
      priceEl.textContent = formatPrice(data.price, data.currency);
      changeEl.textContent = formatChange(data.change, data.change_percent);
      changeEl.className = `stock-modal-change ${changeDirClass(data.change)}`;

      if (!data.points || data.points.length < 2) {
        stockChartStatus.textContent = "No chart data for this range.";
        return;
      }
      stockChartStatus.textContent = "";
      currentChart = {
        points: data.points,
        currency: data.currency,
        up: (data.change ?? 0) >= 0,
        range,
      };
      drawChart();
    } catch (err) {
      stockChartStatus.textContent = err.message;
    }
  }

  function selectRange(range) {
    if (range === activeRange) return;
    activeRange = range;
    stockModal.querySelectorAll(".range-tab").forEach((tab) => {
      tab.classList.toggle("is-active", tab.dataset.range === range);
    });
    loadStockHistory();
  }

  function canvasContext() {
    const ctx = stockChartCanvas.getContext("2d");
    const ratio = window.devicePixelRatio || 1;
    const rect = stockChartCanvas.getBoundingClientRect();
    stockChartCanvas.width = Math.max(1, Math.round(rect.width * ratio));
    stockChartCanvas.height = Math.max(1, Math.round(rect.height * ratio));
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    return { ctx, width: rect.width, height: rect.height };
  }

  function clearCanvas() {
    const { ctx, width, height } = canvasContext();
    ctx.clearRect(0, 0, width, height);
  }

  function chartGeometry(width, height) {
    return { padX: 8, padTop: 12, padBottom: 22, width, height };
  }

  function chartPointToXY(index, value, geo, chart) {
    const { points } = chart;
    const values = points.map((p) => p.close);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min || 1;
    const plotW = geo.width - geo.padX * 2;
    const plotH = geo.height - geo.padTop - geo.padBottom;
    const x = geo.padX + (points.length === 1 ? 0 : (index / (points.length - 1)) * plotW);
    const y = geo.padTop + (1 - (value - min) / span) * plotH;
    return { x, y, min, max };
  }

  function drawChart() {
    if (!currentChart) return;
    const { ctx, width, height } = canvasContext();
    ctx.clearRect(0, 0, width, height);
    const geo = chartGeometry(width, height);
    const { points } = currentChart;

    const color = getComputedStyle(document.documentElement)
      .getPropertyValue(currentChart.up ? "--up" : "--down")
      .trim();

    const coords = points.map((p, i) => {
      const { x, y } = chartPointToXY(i, p.close, geo, currentChart);
      return { x, y };
    });

    const gradient = ctx.createLinearGradient(0, geo.padTop, 0, height - geo.padBottom);
    gradient.addColorStop(0, hexToRgba(color, 0.28));
    gradient.addColorStop(1, hexToRgba(color, 0));

    ctx.beginPath();
    ctx.moveTo(coords[0].x, height - geo.padBottom);
    coords.forEach((c) => ctx.lineTo(c.x, c.y));
    ctx.lineTo(coords[coords.length - 1].x, height - geo.padBottom);
    ctx.closePath();
    ctx.fillStyle = gradient;
    ctx.fill();

    ctx.beginPath();
    coords.forEach((c, i) => (i === 0 ? ctx.moveTo(c.x, c.y) : ctx.lineTo(c.x, c.y)));
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.lineJoin = "round";
    ctx.stroke();

    currentChart.coords = coords;
  }

  function hexToRgba(hex, alpha) {
    let h = hex.replace("#", "");
    if (h.length === 3) h = h.split("").map((c) => c + c).join("");
    const num = parseInt(h, 16);
    const r = (num >> 16) & 255;
    const g = (num >> 8) & 255;
    const b = num & 255;
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }

  function formatChartTime(ts, range) {
    const date = new Date(ts * 1000);
    if (range === "1d" || range === "1w") {
      return date.toLocaleString("en-GB", {
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
      });
    }
    return date.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
  }

  function handleChartHover(e) {
    if (!currentChart || !currentChart.coords) {
      stockChartTooltip.hidden = true;
      return;
    }
    const rect = stockChartCanvas.getBoundingClientRect();
    const x = e.clientX - rect.left;
    let nearest = 0;
    let best = Infinity;
    currentChart.coords.forEach((c, i) => {
      const d = Math.abs(c.x - x);
      if (d < best) {
        best = d;
        nearest = i;
      }
    });
    const point = currentChart.points[nearest];
    const coord = currentChart.coords[nearest];
    stockChartTooltip.hidden = false;
    stockChartTooltip.style.left = `${coord.x}px`;
    stockChartTooltip.style.top = `${coord.y}px`;
    stockChartTooltip.innerHTML = `
      <span class="tt-price">${formatPrice(point.close, currentChart.currency)}</span>
      <span class="tt-time">${formatChartTime(point.t, currentChart.range)}</span>
    `;
  }

  function bindStockModal() {
    if (!stockModal) return;

    stockModal.querySelector(".stock-modal-close").addEventListener("click", closeStockModal);
    stockModal.querySelectorAll("[data-close]").forEach((el) => {
      el.addEventListener("click", closeStockModal);
    });

    stockModal.querySelectorAll(".range-tab").forEach((tab) => {
      tab.addEventListener("click", () => selectRange(tab.dataset.range));
    });

    stockChartCanvas.addEventListener("mousemove", handleChartHover);
    stockChartCanvas.addEventListener("mouseleave", () => {
      stockChartTooltip.hidden = true;
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape" && !stockModal.hidden) closeStockModal();
    });

    window.addEventListener("resize", () => {
      if (!stockModal.hidden && currentChart) drawChart();
      if (officeTempData) drawOfficeCharts();
    });
  }

  function init() {
    initTheme();
    updateClock();
    setInterval(updateClock, 1000);

    themeToggle.addEventListener("click", toggleTheme);
    bindLocationSearch();
    bindLinks();
    bindWorldClocks();
    bindStocks();
    bindStockModal();
    bindCollapsibleCards();

    bindSectionRefresh(weatherRefresh, "weather-card", "weather");
    bindSectionRefresh(newsRefresh, "news-card", "news");
    bindSectionRefresh(nicDocsRefresh, "nic-docs-card", "nic-docs");
    bindSectionRefresh(amdNewsRefresh, "amd-news-card", "amd-news");
    bindSectionRefresh(historyRefresh, "history-card", "history");
    bindSectionRefresh(linksRefresh, "links-card", "links");
    bindSectionRefresh(officeTempRefresh, "office-temp-card", "office-temp");
    bindSectionRefresh(bingRefresh, "bing-card", "bing");
    bindSectionRefresh(nasaRefresh, "nasa-card", "nasa");
    bindSectionRefresh(rugbyRefresh, "rugby-card", "rugby");
    bindSectionRefresh(
      internationalRugbyRefresh,
      "international-rugby-card",
      "international-rugby"
    );
    bindSectionRefresh(
      searchAnalysisRefresh,
      "search-analysis-card",
      "search-analysis"
    );
    bindSearchAnalysisForm();

    if (locationSearch) {
      locationSearch.placeholder = currentLocation.name;
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
