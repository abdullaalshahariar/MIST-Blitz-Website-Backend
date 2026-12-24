/* ==========================================================================
   MIST BLITZ — Landing Page Scripts (Vanilla JS)
   Zero dependencies. Easy to edit directly!
   ========================================================================== */

// Edit this array to add, update, or remove News & Updates cards.
const NEWS_ITEMS = [
  {
    title: "The 1st Bangladesh Formula Student & Automotive Engineering Summit",
    excerpt:
      "The 1st Bangladesh Formula Student & Automotive Engineering Summit is a pioneering event aimed at bringing together students, engineers, researchers, and industry professionals in the field of automotive engineering. The summit will focus on innovation, vehicle dynamics, motorsports engineering and the development of Formula Student teams in Bangladesh.",
    category: "Event",
    image: "assets/news/news-1.jpg",
    date: "2026-04-12T09:05:55.522Z",
  },
  {
    title: "MIST BLITZ is recruiting passionate students",
    excerpt:
      "MIST BLITZ is recruiting passionate students from all departments for the 2026-27 session to build our next car and compete globally. Who Can Apply: Students from ANY DEPARTMENT of MIST.",
    category: "Announcement",
    image: "assets/news/news-2.jpg",
    date: "2026-04-12T09:02:37.577Z",
  },
  {
    title: "Team @kilo_flight joined us for a technical review and knowledge exchange session",
    excerpt:
      "Team @kilo_flight joined us for a technical review and knowledge exchange session on our Formula Student car Furiosa 1.0. A valuable interaction contributing to stronger collaboration among Bangladeshi FSAE teams.",
    category: "Event",
    image: "assets/news/news-3.jpg",
    date: "2026-04-12T08:25:31.734Z",
  },
];

// 1. Navbar scrolled background & mobile drawer toggle
const navbar = document.getElementById("navbar");
const menuToggle = document.getElementById("menu-toggle");
const mobileMenu = document.getElementById("mobile-menu");

function updateNavbar() {
  if (!navbar) return;
  navbar.classList.toggle("scrolled", window.scrollY > 40);
}

function setMenuOpen(isOpen) {
  if (!menuToggle || !mobileMenu) return;
  mobileMenu.hidden = !isOpen;
  menuToggle.setAttribute("aria-expanded", String(isOpen));
  const iconMenu = menuToggle.querySelector(".icon-menu");
  const iconClose = menuToggle.querySelector(".icon-close");
  if (iconMenu) iconMenu.hidden = isOpen;
  if (iconClose) iconClose.hidden = !isOpen;
  document.body.style.overflow = isOpen ? "hidden" : "";
}

window.addEventListener("scroll", updateNavbar, { passive: true });
updateNavbar();

if (menuToggle && mobileMenu) {
  menuToggle.addEventListener("click", () => setMenuOpen(mobileMenu.hidden));
  mobileMenu.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => setMenuOpen(false));
  });
  window.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !mobileMenu.hidden) setMenuOpen(false);
  });
}

// 2. Hero live stopwatch (MM:SS.mmm)
const heroTimer = document.getElementById("hero-timer");
if (heroTimer) {
  const startTime = Date.now();
  setInterval(() => {
    const elapsed = Date.now() - startTime;
    const minutes = String(Math.floor(elapsed / 60000)).padStart(2, "0");
    const seconds = String(Math.floor((elapsed % 60000) / 1000)).padStart(2, "0");
    const ms = String(elapsed % 1000).padStart(3, "0");
    heroTimer.textContent = `${minutes}:${seconds}.${ms}`;
  }, 50);
}

// 3. Furiosa 1.0 photo slideshow & interactive specs
const slides = Array.from(document.querySelectorAll(".slide"));
const dots = Array.from(document.querySelectorAll(".slide-dot"));
const slideLabel = document.getElementById("slide-label");
let activeSlide = 0;

function showSlide(index) {
  activeSlide = (index + slides.length) % slides.length;
  slides.forEach((slide, i) => slide.classList.toggle("active", i === activeSlide));
  dots.forEach((dot, i) => {
    const selected = i === activeSlide;
    dot.classList.toggle("active", selected);
    dot.setAttribute("aria-selected", String(selected));
  });
  if (slideLabel && slides[activeSlide]) {
    slideLabel.textContent = slides[activeSlide].dataset.label || "";
  }
}

if (slides.length > 0) {
  dots.forEach((dot) => {
    dot.addEventListener("click", () => {
      const idx = Number(dot.dataset.slide);
      showSlide(idx);
      resetSlideTimer();
    });
  });

  let slideTimer = setInterval(() => showSlide(activeSlide + 1), 3500);
  function resetSlideTimer() {
    clearInterval(slideTimer);
    slideTimer = setInterval(() => showSlide(activeSlide + 1), 3500);
  }
}

const specItems = Array.from(document.querySelectorAll(".spec-item"));
specItems.forEach((btn) => {
  btn.addEventListener("click", () => {
    specItems.forEach((item) => item.classList.remove("active"));
    btn.classList.add("active");
  });
});

// 4. Render News & Updates cards
function formatRelativeDate(isoDate) {
  const days = Math.floor((Date.now() - new Date(isoDate).getTime()) / 86400000);
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 30) return `${days} days ago`;
  const months = Math.floor(days / 30);
  return months < 12 ? `${months}mo ago` : `${Math.floor(months / 12)}y ago`;
}

function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}

const newsGrid = document.getElementById("news-grid");
if (newsGrid) {
  newsGrid.innerHTML = NEWS_ITEMS.map((item) => {
    const categoryClass = item.category.toLowerCase();
    return `
      <article class="news-card">
        <div class="news-card-accent"></div>
        <div class="news-thumb">
          <img src="${escapeHtml(item.image)}" alt="${escapeHtml(item.title)}" loading="lazy">
          <div class="news-thumb-fade"></div>
        </div>
        <div class="news-body">
          <div class="news-meta">
            <span class="news-badge ${escapeHtml(categoryClass)}">${escapeHtml(item.category)}</span>
            <span class="news-date">${escapeHtml(formatRelativeDate(item.date))}</span>
          </div>
          <h3 class="news-title">${escapeHtml(item.title)}</h3>
          <p class="news-excerpt">${escapeHtml(item.excerpt)}</p>
          <div class="news-foot">
            <span class="news-foot-dot"></span>
            <span>MIST BLITZ · Formula Student</span>
          </div>
        </div>
      </article>
    `;
  }).join("");
}

// 5. Scroll reveal animations
const revealEls = document.querySelectorAll("[data-reveal]");
if ("IntersectionObserver" in window) {
  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          observer.unobserve(entry.target);
        }
      });
    },
    { threshold: 0.12 }
  );
  revealEls.forEach((el) => observer.observe(el));
} else {
  revealEls.forEach((el) => el.classList.add("is-visible"));
}
