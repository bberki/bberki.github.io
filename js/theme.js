// Design dock. The inline <head> snippet applies a saved theme before first paint;
// this script builds the dock (one button per design) and reveals it.
// Theme ids come from <html data-themes>.
(function () {
    var root = document.documentElement;
    var link = document.getElementById("theme-css");
    var box = document.querySelector(".theme-switcher");
    var list = box && box.querySelector(".theme-options");
    var current = box && box.querySelector(".theme-current");
    if (!link || !box || !list) return;

    var KEY = "bberki-portfolio-theme";
    var LIGHT = ["mono", "emerald", "paper", "terminal", "grid", "gallery"];
    // page color and accent color of each design, for the swatch dots
    var SWATCH = {
        default: ["#0d1117", "#5eb6ff"],
        mono: ["#fafafa", "#171717"],
        midnight: ["#010102", "#5e6ad2"],
        emerald: ["#1c1c1c", "#3ecf8e"],
        paper: ["#ffffff", "#5645d4"],
        terminal: ["#ffffff", "#ff5f56"],
        grid: ["#ffffff", "#08872b"],
        gallery: ["#f5f5f7", "#0066cc"]
    };
    var ids = (root.getAttribute("data-themes") || "default").trim().split(/\s+/);
    var active = ids.indexOf(root.dataset.theme) > -1 ? root.dataset.theme : "default";
    var buttons = [];

    function label(id) {
        return id.charAt(0).toUpperCase() + id.slice(1);
    }

    function mark(id) {
        buttons.forEach(function (b) {
            b.setAttribute("aria-pressed", b.value === id ? "true" : "false");
        });
        if (current) current.textContent = label(id);
    }

    function apply(id) {
        if (ids.indexOf(id) === -1 || id === active) return;
        active = id;
        link.href = "themes/" + id + ".css";
        root.dataset.theme = id;
        var scheme = document.querySelector('meta[name="color-scheme"]');
        if (scheme) scheme.content = LIGHT.indexOf(id) > -1 ? "light" : "dark";
        mark(id);
        try {
            localStorage.setItem(KEY, id);
        } catch (e) {
            // storage blocked: the choice lasts for this page view only
        }
    }

    ids.forEach(function (id) {
        var li = document.createElement("li");
        var b = document.createElement("button");
        b.type = "button";
        b.className = "theme-option";
        b.value = id;
        b.title = label(id) + " design";
        var dot = document.createElement("span");
        dot.className = "theme-swatch";
        dot.setAttribute("aria-hidden", "true");
        var c = SWATCH[id] || ["#888", "#ccc"];
        dot.style.setProperty("--sw-bg", c[0]);
        dot.style.setProperty("--sw-accent", c[1]);
        var name = document.createElement("span");
        name.className = "theme-name";
        name.textContent = label(id);
        b.appendChild(dot);
        b.appendChild(name);
        b.addEventListener("click", function () {
            apply(id);
        });
        li.appendChild(b);
        list.appendChild(li);
        buttons.push(b);
    });
    mark(active);

    // Show names when they fit, dots only when not, a tighter dock on narrow phones.
    function fit() {
        box.classList.remove("is-compact", "is-tiny");
        if (box.scrollWidth > box.clientWidth + 1) box.classList.add("is-compact");
        if (box.scrollWidth > box.clientWidth + 1) box.classList.add("is-tiny");
    }

    var first = true;
    try {
        first = !localStorage.getItem(KEY);
    } catch (e) {}
    if (first) box.classList.add("is-new");

    box.hidden = false;
    fit();
    window.addEventListener("resize", fit);
    // a theme switch can change --dock-offset (sidebar layout), so refit once it loads
    link.addEventListener("load", fit);
})();
