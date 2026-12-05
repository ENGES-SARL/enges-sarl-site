/* ENGES SARL — script unique, sans dépendance, sans appel réseau. */
(function () {
  "use strict";

  document.documentElement.classList.remove("no-js");

  /* Menu mobile */
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("is-open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && nav.classList.contains("is-open")) {
        nav.classList.remove("is-open");
        toggle.setAttribute("aria-expanded", "false");
        toggle.focus();
      }
    });
  }

  /* Formulaire de contact : aucune donnée n'est envoyée à un serveur.
     Le message est composé dans le navigateur puis ouvert dans WhatsApp ou la messagerie. */
  var form = document.getElementById("contact-form");
  if (!form) return;

  var WA_NUMBER = form.getAttribute("data-wa");
  var MAIL = form.getAttribute("data-mail");
  var status = document.getElementById("form-status");

  var rules = {
    nom: { required: true, max: 80, msg: "Indiquez votre nom." },
    tel: { required: true, max: 20, pattern: /^[+0-9 ().-]{8,20}$/, msg: "Indiquez un numéro valide, par exemple 6 94 09 45 74." },
    service: { required: true, msg: "Choisissez le type de projet." },
    lieu: { required: false, max: 80 },
    message: { required: true, min: 10, max: 1500, msg: "Décrivez votre besoin en quelques mots (10 caractères au moins)." }
  };

  function clean(v) {
    // Retire les caractères de contrôle et normalise les espaces.
    return String(v || "").replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "").replace(/[ \t]+/g, " ").trim();
  }

  function setError(name, text) {
    var input = form.elements[name];
    var err = document.getElementById("err-" + name);
    if (!input || !err) return;
    if (text) { input.setAttribute("aria-invalid", "true"); err.textContent = text; }
    else { input.removeAttribute("aria-invalid"); err.textContent = ""; }
  }

  function validate() {
    var data = {}, firstBad = null;
    Object.keys(rules).forEach(function (name) {
      var r = rules[name];
      var v = clean(form.elements[name].value);
      var bad = (r.required && !v) ||
                (r.max && v.length > r.max) ||
                (r.min && v.length < r.min) ||
                (v && r.pattern && !r.pattern.test(v));
      setError(name, bad ? (r.msg || "Valeur trop longue.") : "");
      if (bad && !firstBad) firstBad = form.elements[name];
      data[name] = v;
    });
    // Champ piège anti-robots : doit rester vide.
    if (form.elements.site && form.elements.site.value) return null;
    if (firstBad) { firstBad.focus(); return null; }
    return data;
  }

  function compose(d) {
    return [
      "Bonjour ENGES SARL,",
      "",
      "Projet : " + d.service,
      d.lieu ? "Lieu : " + d.lieu : null,
      "",
      d.message,
      "",
      d.nom + " — " + d.tel
    ].filter(function (l) { return l !== null; }).join("\n");
  }

  function send(channel) {
    var d = validate();
    if (!d) { if (status) status.textContent = "Vérifiez les champs signalés."; return; }
    var text = compose(d);
    var url = channel === "mail"
      ? "mailto:" + MAIL + "?subject=" + encodeURIComponent("Demande d'étude — " + d.service) + "&body=" + encodeURIComponent(text)
      : "https://wa.me/" + WA_NUMBER + "?text=" + encodeURIComponent(text);
    if (channel === "mail") { window.location.href = url; }
    else {
      // window.open renvoie null avec "noopener" : on coupe le lien opener à la main.
      var w = window.open(url, "_blank");
      if (w) { w.opener = null; } else { window.location.href = url; }
    }
    if (status) status.textContent = channel === "mail"
      ? "Votre messagerie s'ouvre avec le message prêt à envoyer."
      : "WhatsApp s'ouvre avec le message prêt à envoyer.";
  }

  form.addEventListener("submit", function (e) { e.preventDefault(); send("wa"); });
  var mailBtn = document.getElementById("send-mail");
  if (mailBtn) mailBtn.addEventListener("click", function () { send("mail"); });

  Object.keys(rules).forEach(function (name) {
    form.elements[name].addEventListener("input", function () { setError(name, ""); });
  });
})();
