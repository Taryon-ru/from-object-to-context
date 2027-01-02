(() => {
  "use strict";

  const BASE_PATH = "/from-object-to-context/";
  const ENGLISH_PATH = `${BASE_PATH}en/`;
  const currentPath = window.location.pathname;
  const isEnglish = currentPath.startsWith(ENGLISH_PATH);
  const targetUrl = isEnglish
    ? `${BASE_PATH}${currentPath.slice(ENGLISH_PATH.length)}`
    : `${ENGLISH_PATH}${currentPath.slice(BASE_PATH.length)}`;

  const link = document.createElement("a");
  link.className = "language-switch";
  link.href = targetUrl;
  link.lang = isEnglish ? "ru" : "en";
  link.textContent = isEnglish ? "Русский" : "English";
  link.setAttribute("aria-label", isEnglish ? "Читать на русском" : "Read in English");

  const header = document.querySelector(".menu-bar");
  if (header && !header.querySelector(".language-switch")) {
    header.appendChild(link);
  }
})();
