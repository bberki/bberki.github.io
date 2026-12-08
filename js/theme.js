// Theme switcher. The inline <head> snippet applies a saved theme before first paint;
// this script fills and reveals the switcher. Theme ids come from <html data-themes>.
(function () {
    var root = document.documentElement;
    var link = document.getElementById("theme-css");
    var box = document.querySelector(".theme-switcher");
    var select = document.getElementById("theme-select");
    if (!link || !box || !select) return;

    var LIGHT = ["mono", "emerald", "paper", "terminal", "grid", "gallery"];
    var ids = (root.getAttribute("data-themes") || "default").trim().split(/\s+/);
    var current = ids.indexOf(root.dataset.theme) > -1 ? root.dataset.theme : "default";

    ids.forEach(function (id) {
        var option = document.createElement("option");
        option.value = id;
        option.textContent = id.charAt(0).toUpperCase() + id.slice(1);
        select.appendChild(option);
    });
    select.value = current;

    select.addEventListener("change", function () {
        var id = select.value;
        if (ids.indexOf(id) === -1) return;
        link.href = "themes/" + id + ".css";
        root.dataset.theme = id;
        var scheme = document.querySelector('meta[name="color-scheme"]');
        if (scheme) scheme.content = LIGHT.indexOf(id) > -1 ? "light" : "dark";
        try {
            localStorage.setItem("bberki-portfolio-theme", id);
        } catch (e) {
            // storage blocked: the choice lasts for this page view only
        }
    });

    box.hidden = false;
})();
