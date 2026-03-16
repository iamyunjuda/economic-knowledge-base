// SNB toggle for mobile
document.addEventListener('DOMContentLoaded', function () {
  var toggle = document.querySelector('.snb-toggle');
  var snb = document.querySelector('.snb');

  if (toggle && snb) {
    toggle.addEventListener('click', function () {
      snb.classList.toggle('open');
    });

    document.addEventListener('click', function (e) {
      if (snb.classList.contains('open') && !snb.contains(e.target) && e.target !== toggle) {
        snb.classList.remove('open');
      }
    });
  }

  // Highlight active link in SNB
  var currentPath = window.location.pathname.split('/').pop();
  var links = document.querySelectorAll('.snb-link');
  links.forEach(function (link) {
    if (link.getAttribute('href') && link.getAttribute('href').indexOf(currentPath) !== -1) {
      link.classList.add('active');
    }
  });
});
