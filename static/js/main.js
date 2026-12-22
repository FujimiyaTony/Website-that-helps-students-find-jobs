// ===== KGU JOB HUB - MAIN JS =====

// Navbar scroll effect — nền đậm hơn khi cuộn để che nội dung phía dưới
const navbar = document.querySelector('.navbar-glass');
if (navbar) {
  window.addEventListener('scroll', () => {
    navbar.classList.toggle('scrolled', window.scrollY > 20);
  });
}

// Scroll reveal
const revealObserver = new IntersectionObserver((entries) => {
  entries.forEach((entry, i) => {
    if (entry.isIntersecting) {
      setTimeout(() => entry.target.classList.add('visible'), i * 100);
      revealObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.1, rootMargin: '0px 0px -50px 0px' });

document.querySelectorAll('.reveal').forEach(el => revealObserver.observe(el));

// Counter animation
function animateCounter(el) {
  const target = parseInt(el.dataset.target) || 0;
  if (target === 0) {
    el.textContent = '0' + (el.dataset.suffix || '');
    return;
  }
  const duration = 2000;
  const start = performance.now();

  function update(currentTime) {
    const elapsed = currentTime - start;
    const progress = Math.min(elapsed / duration, 1);
    
    // Easing function (easeOutExpo)
    const easeProgress = progress === 1 ? 1 : 1 - Math.pow(2, -10 * progress);
    
    const current = Math.floor(target * easeProgress);
    el.textContent = current.toLocaleString() + (el.dataset.suffix || '');
    
    if (progress < 1) {
      requestAnimationFrame(update);
    } else {
      el.textContent = target.toLocaleString() + (el.dataset.suffix || '');
    }
  }
  requestAnimationFrame(update);
}

const counterObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      animateCounter(entry.target);
      counterObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.5 });

document.querySelectorAll('.counter').forEach(el => counterObserver.observe(el));

// Auto-dismiss messages
document.querySelectorAll('[data-message]').forEach(msg => {
  setTimeout(() => {
    msg.style.transition = 'all 0.5s ease';
    msg.style.opacity = '0';
    msg.style.transform = 'translateX(100%)';
    setTimeout(() => msg.remove(), 500);
  }, 4000);
});

// Ripple effect on buttons
document.querySelectorAll('.btn-primary, .btn-outline').forEach(btn => {
  btn.addEventListener('click', function(e) {
    const ripple = document.createElement('span');
    const rect = this.getBoundingClientRect();
    ripple.style.cssText = `
      position:absolute; border-radius:50%; background:rgba(255,255,255,0.4);
      width:0; height:0; left:${e.clientX - rect.left}px; top:${e.clientY - rect.top}px;
      transform:translate(-50%,-50%); animation:ripple 0.6s ease-out;
      pointer-events:none;
    `;
    this.style.position = 'relative';
    this.style.overflow = 'hidden';
    this.appendChild(ripple);
    setTimeout(() => ripple.remove(), 600);
  });
});

// Add ripple keyframe
const style = document.createElement('style');
style.textContent = `
  @keyframes ripple {
    to { width: 300px; height: 300px; opacity: 0; }
  }
`;
document.head.appendChild(style);

// Smooth scroll for anchor links
document.querySelectorAll('a[href*="#"]').forEach(a => {
  a.addEventListener('click', e => {
    const href = a.getAttribute('href');
    if (!href || href === '#') return;
    const hashIndex = href.indexOf('#');
    const hash = href.substring(hashIndex);
    const targetPath = href.substring(0, hashIndex);

    // Nếu link cùng trang hoặc bắt đầu bằng #
    if (!targetPath || targetPath === window.location.pathname || targetPath === '/') {
      const target = document.querySelector(hash);
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        if (history.pushState) {
          history.pushState(null, null, hash);
        }
      }
    }
  });
});

// Stagger animation for cards
const cardObserver = new IntersectionObserver((entries) => {
  entries.forEach((entry, i) => {
    if (entry.isIntersecting) {
      setTimeout(() => {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
      }, i * 80);
      cardObserver.unobserve(entry.target);
    }
  });
}, { threshold: 0.05 });

document.querySelectorAll('.stat-card').forEach(card => {
  card.style.opacity = '0';
  card.style.transform = 'translateY(20px)';
  card.style.transition = 'all 0.5s cubic-bezier(0.175, 0.885, 0.32, 1.275)';
  cardObserver.observe(card);
});

// Particles background (hero section only)
function createParticles(container) {
  if (!container) return;
  for (let i = 0; i < 15; i++) {
    const p = document.createElement('div');
    const size = Math.random() * 6 + 3;
    p.className = 'particle';
    p.style.cssText = `
      width:${size}px; height:${size}px;
      left:${Math.random() * 100}%;
      top:${Math.random() * 100}%;
      background:rgba(255,255,255,${Math.random() * 0.22 + 0.08});
      animation-duration:${Math.random() * 10 + 8}s;
      animation-delay:${Math.random() * 5}s;
    `;
    container.appendChild(p);
  }
}
createParticles(document.querySelector('.hero-bg'));

// Typing effect
function typeWriter(el, text, speed = 80) {
  if (!el) return;
  el.textContent = '';
  let i = 0;
  const timer = setInterval(() => {
    el.textContent += text[i++];
    if (i >= text.length) clearInterval(timer);
  }, speed);
}
const typeEl = document.querySelector('[data-typewriter]');
if (typeEl) {
  const observer = new IntersectionObserver(entries => {
    if (entries[0].isIntersecting) {
      typeWriter(typeEl, typeEl.dataset.typewriter);
      observer.disconnect();
    }
  });
  observer.observe(typeEl);
}

// Active nav link highlight
const currentPath = window.location.pathname;
document.querySelectorAll('.nav-link').forEach(link => {
  if (link.getAttribute('href') === currentPath) {
    link.classList.add('active');
  }
});

// Form input animation
document.querySelectorAll('.input-modern').forEach(input => {
  input.addEventListener('focus', function() {
    this.parentElement?.classList.add('focused');
  });
  input.addEventListener('blur', function() {
    this.parentElement?.classList.remove('focused');
  });
});

// Toast notification
window.showToast = function(message, type = 'success') {
  const colors = {
    success: 'bg-green-600',
    error: 'bg-red-600',
    warning: 'bg-orange-500',
    info: 'bg-blue-600'
  };
  const icons = { success: 'check_circle', error: 'error', warning: 'warning', info: 'info' };
  const toast = document.createElement('div');
  toast.className = `fixed bottom-6 right-6 z-[200] flex items-center gap-3 px-5 py-4 rounded-xl shadow-2xl text-white font-medium ${colors[type]} animate-bounce-in`;
  toast.innerHTML = `<span class="material-symbols-outlined">${icons[type]}</span>${message}`;
  document.body.appendChild(toast);
  setTimeout(() => {
    toast.style.transition = 'all 0.4s ease';
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    setTimeout(() => toast.remove(), 400);
  }, 3500);
};
