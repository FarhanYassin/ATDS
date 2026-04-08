// ATDS - Antigravity Style Interactions

document.addEventListener('DOMContentLoaded', () => {
    initNavScroll();
    initScrollAnimations();
    initParallax();
    initSmoothScroll();
});

// Navigation scroll effect
function initNavScroll() {
    const nav = document.querySelector('.nav');
    const scrollIndicator = document.querySelector('.scroll-indicator');

    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            nav.classList.add('scrolled');
        } else {
            nav.classList.remove('scrolled');
        }

        // Hide scroll indicator when scrolling
        if (scrollIndicator) {
            if (window.scrollY > 100) {
                scrollIndicator.style.opacity = '0';
                scrollIndicator.style.visibility = 'hidden';
            } else {
                scrollIndicator.style.opacity = '1';
                scrollIndicator.style.visibility = 'visible';
            }
        }
    });
}

// Scroll-triggered animations
function initScrollAnimations() {
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -100px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, observerOptions);

    // Elements to animate on scroll
    const animateElements = document.querySelectorAll(
        '.feature-item, .step, .threat-item, .section-label, .section-title, .tech-visual'
    );

    animateElements.forEach((el, i) => {
        el.style.opacity = '0';
        el.style.transform = 'translateY(40px)';
        el.style.transition = `all 0.8s cubic-bezier(0.16, 1, 0.3, 1) ${i % 5 * 0.1}s`;
        observer.observe(el);
    });

    // Add visible class styles
    const style = document.createElement('style');
    style.textContent = `
        .visible {
            opacity: 1 !important;
            transform: translateY(0) !important;
        }
    `;
    document.head.appendChild(style);
}

// Cursor glow effect
function initParallax() {
    const cursorGlow = document.getElementById('cursorGlow');
    const heroCard = document.querySelector('.hero-card');

    if (!cursorGlow) return;

    // Smooth cursor following
    let mouseX = 0, mouseY = 0;
    let glowX = 0, glowY = 0;

    document.addEventListener('mousemove', (e) => {
        mouseX = e.clientX;
        mouseY = e.clientY;
    });

    // Smooth animation loop
    function animate() {
        // Ease the glow position
        glowX += (mouseX - glowX) * 0.08;
        glowY += (mouseY - glowY) * 0.08;

        cursorGlow.style.left = glowX + 'px';
        cursorGlow.style.top = glowY + 'px';

        requestAnimationFrame(animate);
    }
    animate();

    // Hide glow when mouse leaves window
    document.addEventListener('mouseleave', () => {
        cursorGlow.classList.add('hidden');
    });

    document.addEventListener('mouseenter', () => {
        cursorGlow.classList.remove('hidden');
    });

    // Hero card subtle parallax
    if (heroCard) {
        document.addEventListener('mousemove', (e) => {
            const x = (e.clientX - window.innerWidth / 2) / 40;
            const y = (e.clientY - window.innerHeight / 2) / 40;

            heroCard.style.transform = `
                translateY(-50%) 
                perspective(1000px) 
                rotateY(${-5 + x * 0.3}deg) 
                rotateX(${5 - y * 0.3}deg)
            `;
        });
    }
}

// Smooth scroll for anchor links
function initSmoothScroll() {
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            const href = this.getAttribute('href');
            if (href === '#') return;

            e.preventDefault();
            const target = document.querySelector(href);

            if (target) {
                const offsetTop = target.offsetTop - 100;
                window.scrollTo({
                    top: offsetTop,
                    behavior: 'smooth'
                });
            }
        });
    });
}

// Copy command function
function copyCmd() {
    const code = document.querySelector('.cta-code code').textContent;
    navigator.clipboard.writeText(code.replace('$ ', '')).then(() => {
        const btn = document.querySelector('.copy-btn');
        btn.textContent = 'Copied!';
        btn.style.background = '#22c55e';
        btn.style.color = '#000';

        setTimeout(() => {
            btn.textContent = 'Copy';
            btn.style.background = '';
            btn.style.color = '';
        }, 2000);
    });
}

// Typing effect for code window
function initTypingEffect() {
    const codeBody = document.querySelector('.code-body code');
    if (!codeBody) return;

    const originalContent = codeBody.innerHTML;
    codeBody.innerHTML = '';

    let i = 0;
    const typeInterval = setInterval(() => {
        if (i < originalContent.length) {
            codeBody.innerHTML = originalContent.slice(0, i + 1);
            i++;
        } else {
            clearInterval(typeInterval);
        }
    }, 20);
}

// Counter animation for stats
function animateCounters() {
    const counters = document.querySelectorAll('.stat-value');

    counters.forEach(counter => {
        const target = counter.textContent;
        const isNumber = !isNaN(parseInt(target));

        if (isNumber) {
            const num = parseInt(target.replace(/,/g, ''));
            let current = 0;
            const increment = num / 60;

            const updateCounter = () => {
                current += increment;
                if (current < num) {
                    counter.textContent = Math.ceil(current).toLocaleString();
                    requestAnimationFrame(updateCounter);
                } else {
                    counter.textContent = num.toLocaleString();
                }
            };

            updateCounter();
        }
    });
}

// Initialize counter animation when hero is visible
const heroObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            setTimeout(animateCounters, 500);
            heroObserver.disconnect();
        }
    });
}, { threshold: 0.5 });

const heroCard = document.querySelector('.hero-card');
if (heroCard) {
    heroObserver.observe(heroCard);
}

// Add magnetic effect to buttons
document.querySelectorAll('.btn-primary, .btn-ghost').forEach(btn => {
    btn.addEventListener('mousemove', (e) => {
        const rect = btn.getBoundingClientRect();
        const x = e.clientX - rect.left - rect.width / 2;
        const y = e.clientY - rect.top - rect.height / 2;

        btn.style.transform = `translate(${x * 0.1}px, ${y * 0.1}px)`;
    });

    btn.addEventListener('mouseleave', () => {
        btn.style.transform = '';
    });
});

// Reveal elements on scroll with stagger
const revealOnScroll = () => {
    const reveals = document.querySelectorAll('.feature-item, .threat-item');

    reveals.forEach((el, i) => {
        const rect = el.getBoundingClientRect();
        const windowHeight = window.innerHeight;

        if (rect.top < windowHeight - 100) {
            setTimeout(() => {
                el.style.opacity = '1';
                el.style.transform = 'translateY(0)';
            }, i * 100);
        }
    });
};

window.addEventListener('scroll', revealOnScroll);
