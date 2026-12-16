async function mountFeierabend(bridge) {
  const selector =
    '[data-workspace-area="composer"][data-chat-composer-overlay]:not([inert])';
  const host = document.createElement("t3-feierabend");
  const root = host.attachShadow({ mode: "open" });
  function element(tag, text, cls) {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function button(label, fn, cls, title) {
    const b = element("button", label, cls);
    b.type = "button";
    b.onclick = fn;
    if (title) {
      b.title = title;
      b.setAttribute("aria-label", title);
    }
    return b;
  }
  const css = element(
    "style",
    `
:host{--ink:#202c40;--sub:#596679;--border:#dce1e8;--panel:#fff;--hover:#edf2f8;--good:#008457;--bad:#d52234;font:12px/1.35 Arial,sans-serif;color:var(--ink)}
:host([dark]){--ink:#eef0f4;--sub:#bac2ce;--border:#414653;--panel:#20232b;--hover:#333a46;--good:#53dc9e;--bad:#ff777d}
*{box-sizing:border-box}
.bar,.route,.heading,.choices,.actions{display:flex;align-items:center;gap:6px}
.bar{justify-content:flex-end;flex-wrap:wrap;padding:2px 10px 3px;min-height:28px}
.route+.route{border-left:1px solid var(--border);padding-left:12px;margin-left:6px}
button,input,textarea{font:inherit;color:inherit;background:none;border:none;border-radius:6px;padding:5px}
button{cursor:pointer;white-space:nowrap}button:hover{background:var(--hover)}button:focus-visible,input:focus,textarea:focus{outline:2px solid #5186db}
.badge,.badge:hover{background:var(--line);font-weight:bold;min-width:22px;padding:3px 6px;border-radius:5px;color:white}
.badge:hover{filter:brightness(1.16)}
.stop{font-weight:600;max-width:min(300px,50vw);overflow:hidden;text-overflow:ellipsis;padding:3px}
.time{position:relative;text-align:center;min-width:28px;font-size:13px;font-weight:bold}
.time.on:before,.time.late:before{content:'';position:absolute;left:0;top:0;width:6px;height:6px;background:radial-gradient(circle at 100% 100%,transparent 1px,currentColor 1px 2px,transparent 2px 4px,currentColor 4px 5.5px,transparent 5.5px);color:var(--good)}
.time.late:before{color:var(--bad)}
.time.on:after,.time.late:after{content:'';position:absolute;bottom:-2px;left:calc(50% - 1.5px);width:3px;height:3px;border-radius:100%;background:currentColor}
small,.scheduled,.secondary{color:var(--sub)}
.panel a{display:inline-block;margin-top:12px;color:var(--sub);font-size:11px;text-underline-offset:2px}
.panel a:hover{color:var(--ink)}
.panel{position:fixed;inset:auto 12px 40px auto;margin:0;width:min(342px,96vw);max-height:80vh;padding:14px;border:1px solid var(--border);border-radius:14px;background:var(--panel);color:var(--ink);box-shadow:0 12px 44px #0003}
.heading{justify-content:space-between;font-size:14px;font-weight:bold;margin-bottom:8px}
label{display:flex;align-items:center;gap:6px;margin:6px 0 12px}
input[type=checkbox]{width:auto;margin:0}
input,textarea{border:1px solid var(--border);width:100%;padding:9px;margin:2px 0 10px}
textarea{height:240px;font:12px/1.5 monospace;resize:vertical}
.list{max-height:42vh;overflow:auto;display:grid;gap:3px}
.choices{flex-wrap:wrap;padding:4px 0 10px}
.item{text-align:left;padding:8px;white-space:normal}
.actions{justify-content:space-between;border-top:1px solid var(--border);padding-top:8px;margin-top:8px}
.danger{color:var(--bad)}.primary{background:#2759b7;color:white;padding:7px 12px}.primary:hover{background:#16459c}
`,
  );
  const bar = element("div", undefined, "bar"),
    panel = element("div", undefined, "panel");
  panel.popover = "auto";
  root.append(css, bar, panel);
  for (const event of ["pointerdown", "click", "keydown", "keyup"])
    root.addEventListener(event, (e) => e.stopPropagation());
  let config = (await bridge.load()) ?? {
    refreshSeconds: 5,
    lateAfterSeconds: 60,
    routes: [],
  };
  let feedError;
  let rows = [],
    timer,
    version = 0;
  async function ask(action, params = {}) {
    const response = await bridge.request({ action, ...params });
    if (response.error) throw Error(response.error);
    return response.result;
  }
  const colors = {
    U1: "#ce151c",
    U2: "#93519a",
    U3: "#d75b00",
    U4: "#008357",
    U6: "#895328",
  };
  function badge(r, fn) {
    const b = button(r.line, fn, "badge", "Choose line · " + r.line);
    b.style.setProperty(
      "--line",
      r.color ||
        colors[r.line] ||
        (/[AB]$|^N/i.test(r.line) ? "#175aa1" : "#c81018"),
    );
    return b;
  }
  function draw() {
    const focused = [...bar.querySelectorAll("button")].indexOf(
      root.activeElement,
    );
    bar.replaceChildren();
    config.routes.forEach((r, i) => {
      const group = element("div", undefined, "route");
      group.append(
        badge(r, () => chooseLine(i)),
        button(
          config.showDirection
            ? r.label + " → " + r.direction.split(",")[0]
            : r.label,
          () => chooseStop(i, r.line),
          "stop",
          r.label + " → " + r.direction,
        ),
      );
      for (let n = 0; n < 2; n++) {
        const trip = rows[i]?.[n];
        const marker = element(
          "span",
          trip?.minutes === 0 ? "*" : (trip?.minutes ?? "–"),
          "time " + (trip?.status ?? "scheduled"),
        );
        marker.title = trip
          ? { scheduled: "Timetable only", late: "Delayed", on: "On time" }[
              trip.status
            ]
          : feedError || "No current departure";
        group.append(marker);
      }
      group.append(element("small", "MIN"));
      bar.append(group);
    });
    bar.append(button("⋯", manage, "secondary", "Manage connections"));
    bar.querySelectorAll("button")[focused]?.focus({ preventScroll: true });
  }
  async function poll() {
    clearTimeout(timer);
    const started = Date.now();
    const id = ++version;
    if (document.hidden || !host.isConnected || !config.routes.length) return;
    try {
      const fresh = await ask("departures", { config });
      if (id === version) {
        rows = fresh;
        feedError = undefined;
      }
    } catch (error) {
      if (id === version) {
        rows = [];
        feedError = error.message;
      }
    }
    if (id === version) {
      draw();
      timer = setTimeout(
        poll,
        Math.max(300, config.refreshSeconds * 1000 - (Date.now() - started)),
      );
    }
  }
  function mount() {
    if (document.querySelector("t3-feierabend") && !host.isConnected) return;
    const target = document.querySelector(selector);
    host.toggleAttribute(
      "dark",
      document.documentElement.classList.contains("dark"),
    );
    if (target && host.parentNode !== target) {
      target.append(host);
      rows = [];
      draw();
      poll();
    } else if (!target && host.isConnected) {
      host.remove();
      poll();
    }
  }
  new MutationObserver(() => {
    if (!host.isConnected || !host.parentElement.matches(selector)) mount();
  }).observe(document.documentElement, {
    subtree: true,
    childList: true,
    attributes: true,
    attributeFilter: ["inert", "data-chat-composer-overlay"],
  });
  new MutationObserver(mount).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["class"],
  });
  document.addEventListener("visibilitychange", () => {
    rows = [];
    draw();
    poll();
  });
  bridge.subscribe((next) => {
    config = next;
    if (panel.matches(":popover-open")) panel.hidePopover();
    rows = [];
    draw();
    poll();
  });
  mount();
  function screen(title, index, back) {
    const heading = element("div", undefined, "heading");
    if (back) heading.append(button("‹", back, "secondary", "Back"));
    heading.append(
      element("span", title),
      button("×", () => panel.hidePopover(), "secondary", "Close"),
    );
    const content = element("div", "Loading…");
    panel.setAttribute("aria-label", title);
    panel.setAttribute("role", "dialog");
    panel.replaceChildren(heading, content);
    if (config.routes[index]) {
      const actions = element("div", undefined, "actions");
      actions.append(
        button(
          "Remove connection",
          () =>
            save({
              ...config,
              routes: config.routes.filter((_, i) => i !== index),
            }),
          "danger",
        ),
      );
      panel.append(actions);
    }
    const credit = element("a", "Wiener Linien Open Data");
    credit.href =
      "https://www.wienerlinien.at/ogd_realtime/doku/ogd/wienerlinien-echtzeitdaten-dokumentation.pdf";
    credit.target = "_blank";
    credit.rel = "noopener noreferrer";
    panel.append(credit);
    panel.showPopover();
    return content;
  }
  async function save(next) {
    await bridge.save(next);
    if (panel.matches(":popover-open")) panel.hidePopover();
  }
  const normalize = (s) =>
    s
      .toLowerCase()
      .replaceAll("ß", "ss")
      .normalize("NFD")
      .replace(/\p{M}/gu, "");
  function filterBox(content, hint, render) {
    const input = element("input");
    input.type = "search";
    input.placeholder = hint;
    input.setAttribute("aria-label", hint);
    const list = element("div", undefined, "list");
    content.replaceChildren(input, list);
    input.oninput = () => {
      list.replaceChildren();
      render(list, normalize(input.value.trim()));
      list.scrollTop = 0;
      if (!list.childElementCount) list.textContent = "No matches";
    };
    input.oninput();
    input.focus();
  }
  async function chooseLine(index) {
    const content = screen(
      "Choose a line",
      index,
      config.routes[index] ? undefined : manage,
    );
    try {
      const all = await ask("catalog");
      filterBox(content, "Search D, U6, 13A…", (list, q) => {
        for (const mode of new Set(all.map((r) => r.mode))) {
          const group = element("div", undefined, "choices");
          for (const r of all.filter(
            (r) => r.mode === mode && normalize(r.line).includes(q),
          ))
            group.append(badge(r, () => chooseStop(index, r.line)));
          if (group.childElementCount)
            list.append(element("strong", mode), group);
        }
      });
    } catch (e) {
      content.replaceChildren(
        element("div", e.message),
        button("Retry", () => chooseLine(index), "item"),
      );
    }
  }
  async function chooseStop(index, line) {
    const content = screen(line + " · Choose station", index, () =>
      chooseLine(index),
    );
    try {
      const route = (await ask("catalog")).find(
        (r) => r.line.toLowerCase() === line.toLowerCase(),
      );
      if (!route) {
        content.textContent = "Line not found. Use Back to choose a line.";
        return;
      }
      const stations = Object.entries(route.stations).sort((a, b) =>
        a[1].localeCompare(b[1], "de"),
      );
      filterBox(content, "Search stations", (list, q) => {
        for (const [diva, name] of stations)
          if (normalize(name).includes(q))
            list.append(
              button(
                name,
                () => chooseDirection(index, route.line, diva, name),
                "item",
              ),
            );
      });
    } catch (e) {
      content.replaceChildren(
        element("div", e.message),
        button("Retry", () => chooseStop(index, line), "item"),
      );
    }
  }
  async function chooseDirection(index, line, diva, label) {
    const content = screen(line + " · " + label, index, () =>
      chooseStop(index, line),
    );
    try {
      const options = await ask("directions", { line, diva });
      content.replaceChildren(
        element(
          "small",
          options.length
            ? "DIRECTION"
            : "No current service here. Try another station.",
        ),
      );
      const list = element("div", undefined, "list");
      content.append(list);
      for (const option of options)
        list.append(
          button(
            "→ " + option.direction,
            () => {
              const routes = config.routes.slice();
              if (index > routes.length || index >= 4) return;
              routes[index] = {
                ...option,
                line,
                label,
                ...(routes[index]?.line === line && routes[index].color
                  ? { color: routes[index].color }
                  : {}),
              };
              return save({ ...config, routes });
            },
            "item",
          ),
        );
    } catch (e) {
      content.replaceChildren(
        element("div", e.message),
        button(
          "Retry",
          () => chooseDirection(index, line, diva, label),
          "item",
        ),
      );
    }
  }
  function manage() {
    const content = screen("Connections");
    content.replaceChildren();
    content.className = "list";
    if (config.routes.length < 4) {
      content.append(
        button(
          "Add connection",
          () => chooseLine(config.routes.length),
          "item",
        ),
      );
    }
    const label = element("label");
    const toggle = element("input");
    toggle.type = "checkbox";
    toggle.checked = config.showDirection === true;
    toggle.onchange = () => save({ ...config, showDirection: toggle.checked });
    label.append(toggle, "Show direction");
    content.append(label, button("Edit JSON", editJSON, "item"));
  }
  function editJSON() {
    const content = screen("Connections · JSON", undefined, manage);
    const field = element("textarea");
    field.value = JSON.stringify(config, null, 2);
    field.spellcheck = false;
    const message = element(
      "div",
      "Paste or copy up to four routes. Saved in this browser.",
      "secondary",
    );
    const actions = element("div", undefined, "actions");
    actions.append(
      button("Cancel", () => panel.hidePopover()),
      button(
        "Save",
        async () => {
          try {
            const next = {
              refreshSeconds: 5,
              lateAfterSeconds: 60,
              ...JSON.parse(field.value),
            };
            if (
              Object.keys(next).some(
                (key) =>
                  ![
                    "routes",
                    "refreshSeconds",
                    "lateAfterSeconds",
                    "baseTheme",
                    "showDirection",
                  ].includes(key),
              )
            )
              throw Error("Unknown configuration key.");
            if (
              "showDirection" in next &&
              typeof next.showDirection !== "boolean"
            )
              throw Error("showDirection must be true or false");
            if (!Array.isArray(next.routes) || next.routes.length > 4)
              throw Error("Expected up to four routes.");
            for (const r of next.routes)
              if (
                !Number.isSafeInteger(r.stopId) ||
                r.stopId <= 0 ||
                !["line", "label", "direction"].every(
                  (k) => typeof r[k] === "string" && r[k].trim(),
                ) ||
                r.line.length > 6 ||
                r.label.length > 40 ||
                r.direction.length > 160 ||
                (r.color != null && !/^#[\da-f]{6}$/i.test(r.color))
              )
                throw Error("Check stopId, line, label, direction and color.");
            for (const [key, min, max] of [
              ["refreshSeconds", 5, 300],
              ["lateAfterSeconds", 1, 3600],
            ])
              if (
                !Number.isInteger(next[key]) ||
                next[key] < min ||
                next[key] > max
              )
                throw Error(key + " must be " + min + "–" + max);
            await save(next);
          } catch (e) {
            message.className = "danger";
            message.textContent = e.message;
          }
        },
        "primary",
      ),
    );
    content.replaceChildren(field, message, actions);
  }
}
