// ============================================
// Economic Knowledge Base — Main Script
// ============================================

document.addEventListener('DOMContentLoaded', function () {

  // --- Mobile SNB Toggle ---
  var toggle = document.querySelector('.snb-toggle');
  var snb = document.querySelector('.snb');
  var overlay = document.querySelector('.snb-overlay');

  function openSnb() {
    if (snb) snb.classList.add('open');
    if (overlay) { overlay.style.display = 'block'; requestAnimationFrame(function() { overlay.classList.add('active'); }); }
  }

  function closeSnb() {
    if (snb) snb.classList.remove('open');
    if (overlay) { overlay.classList.remove('active'); setTimeout(function() { overlay.style.display = 'none'; }, 300); }
  }

  if (toggle) toggle.addEventListener('click', function () { snb.classList.contains('open') ? closeSnb() : openSnb(); });
  if (overlay) overlay.addEventListener('click', closeSnb);

  // --- Active SNB link highlight ---
  var currentPath = window.location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.snb-link, .snb-home').forEach(function (link) {
    var href = link.getAttribute('href');
    if (href && href === currentPath) {
      link.classList.add('active');
    }
  });

  // --- Reading Progress Bar ---
  var progressBar = document.querySelector('.reading-progress');
  if (progressBar) {
    window.addEventListener('scroll', function () {
      var scrollTop = window.scrollY;
      var docHeight = document.documentElement.scrollHeight - window.innerHeight;
      var progress = docHeight > 0 ? (scrollTop / docHeight) * 100 : 0;
      progressBar.style.width = Math.min(progress, 100) + '%';
    }, { passive: true });
  }

  // --- Back to Top Button ---
  var backToTop = document.querySelector('.back-to-top');
  if (backToTop) {
    window.addEventListener('scroll', function () {
      if (window.scrollY > 400) {
        backToTop.classList.add('visible');
      } else {
        backToTop.classList.remove('visible');
      }
    }, { passive: true });

    backToTop.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  // --- TOC Active Heading Highlight ---
  var tocLinks = document.querySelectorAll('.toc-box li a');
  if (tocLinks.length > 0) {
    var headings = [];
    tocLinks.forEach(function (link) {
      var id = link.getAttribute('href');
      if (id && id.startsWith('#')) {
        var el = document.getElementById(id.substring(1));
        if (el) headings.push({ el: el, link: link });
      }
    });

    if (headings.length > 0) {
      window.addEventListener('scroll', function () {
        var scrollPos = window.scrollY + 100;
        var currentIdx = 0;

        for (var i = 0; i < headings.length; i++) {
          if (headings[i].el.offsetTop <= scrollPos) {
            currentIdx = i;
          }
        }

        tocLinks.forEach(function (l) { l.classList.remove('active'); });
        headings[currentIdx].link.classList.add('active');
      }, { passive: true });
    }
  }

  // --- Smooth scroll for anchor links ---
  document.querySelectorAll('a[href^="#"]').forEach(function (anchor) {
    anchor.addEventListener('click', function (e) {
      var targetId = this.getAttribute('href').substring(1);
      var target = document.getElementById(targetId);
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    });
  });

});
