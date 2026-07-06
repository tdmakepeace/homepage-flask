(function () {
  "use strict";

  const weatherContent = document.getElementById("weather-content");
  const newsContent = document.getElementById("news-content");
  const historyContent = document.getElementById("history-content");
  const linksList = document.getElementById("links-list");
  const addLinkForm = document.getElementById("add-link-form");
  const locationSearch = document.getElementById("location-search");
  const locationResults = document.getElementById("location-results");
  const bingContent = document.getElementById("bing-content");
  const bingRefresh = document.getElementById("bing-refresh");
  const nasaContent = document.getElementById("nasa-content");
  const nasaRefresh = document.getElementById("nasa-refresh");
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

  const maxTimezoneClocks = window.maxTimezoneClocks || 5;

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

  async function loadWeather() {
    showSkeleton(weatherContent);
    try {
      const res = await fetch(
        `/api/weather?lat=${currentLocation.latitude}&lon=${currentLocation.longitude}`
      );
      if (!res.ok) throw new Error("Failed to load weather");
      weatherData = await res.json();
      if (!selectedWeatherDate) {
        selectedWeatherDate = weatherData.daily?.[0]?.date || todayDateString();
      }
      renderWeather();
    } catch (err) {
      weatherContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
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
    worldClocksList.appendChild(clockEl);
    updateWorldClocks();
    updateClockAddButton();
  }

  function showClockAddPanel() {
    if (clockAddBtn.disabled) return;
    clockAddPanel.hidden = false;
    clockAddBtn.hidden = true;
    clockLocationSearch.value = "";
    clockLocationResults.hidden = true;
    clockLocationSearch.focus();
  }

  function hideClockAddPanel() {
    clockAddPanel.hidden = true;
    clockAddBtn.hidden = false;
    clockLocationSearch.value = "";
    clockLocationResults.hidden = true;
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

  async function loadNews() {
    showSkeleton(newsContent);
    try {
      const res = await fetch("/api/news");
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
      newsContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
    }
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

  async function loadHistory() {
    showSkeleton(historyContent);
    try {
      const res = await fetch("/api/history");
      if (!res.ok) throw new Error("Failed to load history");
      const data = await res.json();
      const ukEvents = data.uk || [];
      const worldEvents = data.world || [];

      if (!ukEvents.length && !worldEvents.length) {
        historyContent.innerHTML = '<p class="empty-msg">No historical events cached yet.</p>';
        return;
      }

      const dateLabel = formatHistoryDate(data.event_date);
      historyContent.innerHTML = `
        <p class="history-meta">${dateLabel}${data.fetched_at ? " · cached from Wikipedia" : ""}</p>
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
      historyContent.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
    }
  }

  function loadBingPhoto() {
    return loadPhotoCard({
      endpoint: "/api/photo/bing",
      content: bingContent,
      button: bingRefresh,
      sourceLabel: "bing.com",
    });
  }

  function loadNasaPhoto() {
    return loadPhotoCard({
      endpoint: "/api/photo/nasa",
      content: nasaContent,
      button: nasaRefresh,
      sourceLabel: "nasa.gov",
    });
  }

  async function loadPhotoCard({ endpoint, content, button, sourceLabel }) {
    if (button) {
      button.disabled = true;
      button.classList.add("is-loading");
    }
    showSkeleton(content);

    try {
      const res = await fetch(endpoint);
      const data = await res.json();
      if (!res.ok || data.error) {
        throw new Error(data.error || "Failed to load photo");
      }
      if (!data.url) throw new Error("No image available");
      await renderPhoto(content, data, sourceLabel);
    } catch (err) {
      content.innerHTML = `<p class="error-msg">${escapeHtml(err.message)}</p>`;
    } finally {
      if (button) {
        button.disabled = false;
        button.classList.remove("is-loading");
      }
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

    loadWeather();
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

  function init() {
    initTheme();
    updateClock();
    setInterval(updateClock, 1000);

    themeToggle.addEventListener("click", toggleTheme);
    bindLocationSearch();
    bindLinks();
    bindWorldClocks();

    if (bingRefresh) {
      bingRefresh.addEventListener("click", loadBingPhoto);
    }
    if (nasaRefresh) {
      nasaRefresh.addEventListener("click", loadNasaPhoto);
    }

    locationSearch.placeholder = currentLocation.name;

    loadWeather();
    loadNews();
    loadHistory();
    loadBingPhoto();
    loadNasaPhoto();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
