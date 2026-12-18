document.addEventListener('DOMContentLoaded', function () {
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // 1. Initialize Lucide icons
    if (window.lucide) {
        window.lucide.createIcons();
    }

    // 1a. Global Dark / Light Mode Switcher
    const applyTheme = (theme) => {
        document.documentElement.setAttribute('data-theme', theme);
        document.documentElement.setAttribute('data-bs-theme', theme);
        localStorage.setItem('ef_theme', theme);
        document.querySelectorAll('.ef-theme-toggle').forEach(btn => {
            const moon = btn.querySelector('.ef-icon-moon');
            const sun = btn.querySelector('.ef-icon-sun');
            if (moon && sun) {
                moon.classList.toggle('d-none', theme === 'dark');
                sun.classList.toggle('d-none', theme !== 'dark');
            }
            btn.setAttribute('aria-label', theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode');
        });
    };

    applyTheme(localStorage.getItem('ef_theme') || 'light');

    document.querySelectorAll('.ef-theme-toggle').forEach(btn => {
        btn.addEventListener('click', () => {
            const current = document.documentElement.getAttribute('data-theme') || 'light';
            applyTheme(current === 'dark' ? 'light' : 'dark');
        });
    });

    // 1b. Rotating hero headline text (every 6 seconds, smooth fade+slide)
    const heroHeadline = document.getElementById('heroRotatingHeadline');
    if (heroHeadline && !prefersReducedMotion) {
        try {
            const phrases = JSON.parse(heroHeadline.dataset.phrases || '[]');
            if (phrases.length > 1) {
                let phraseIdx = 0;
                setInterval(() => {
                    heroHeadline.classList.add('is-swapping');
                    setTimeout(() => {
                        phraseIdx = (phraseIdx + 1) % phrases.length;
                        heroHeadline.textContent = phrases[phraseIdx];
                        heroHeadline.classList.remove('is-swapping');
                    }, 420);
                }, 6000);
            }
        } catch (err) {
            // Keep default headline if JSON parsing fails
        }
    }

    // 2. Scroll-triggered reveal animations with IntersectionObserver
    const revealEls = document.querySelectorAll('[data-reveal]');
    if (revealEls.length > 0) {
        if (prefersReducedMotion || !('IntersectionObserver' in window)) {
            revealEls.forEach(el => el.classList.add('is-visible'));
        } else {
            const observer = new IntersectionObserver((entries, obs) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        const delay = entry.target.dataset.delay || '0';
                        entry.target.style.transitionDelay = `${delay}ms`;
                        entry.target.classList.add('is-visible');
                        obs.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.1, rootMargin: '0px 0px -30px 0px' });

            revealEls.forEach(el => observer.observe(el));
        }
    }

    // 3. Animated dashboard & hero count-up numbers
    const countEls = document.querySelectorAll('[data-countup]');
    if (countEls.length > 0 && !prefersReducedMotion) {
        const animateCount = (el) => {
            const target = parseFloat(el.dataset.countup || '0');
            const prefix = el.dataset.prefix || '';
            const suffix = el.dataset.suffix || '';
            const decimals = parseInt(el.dataset.decimals || '0', 10);
            const duration = 850;
            const start = performance.now();

            const step = (now) => {
                const progress = Math.min(1, (now - start) / duration);
                const eased = 1 - Math.pow(1 - progress, 3);
                const current = target * eased;
                el.textContent = prefix + current.toLocaleString(undefined, {
                    minimumFractionDigits: decimals,
                    maximumFractionDigits: decimals,
                }) + suffix;
                if (progress < 1) {
                    requestAnimationFrame(step);
                }
            };
            requestAnimationFrame(step);
        };

        if ('IntersectionObserver' in window) {
            const countObserver = new IntersectionObserver((entries, obs) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        animateCount(entry.target);
                        obs.unobserve(entry.target);
                    }
                });
            }, { threshold: 0.2 });
            countEls.forEach(el => countObserver.observe(el));
        } else {
            countEls.forEach(animateCount);
        }
    }

    // 4. Desktop & tablet collapsible sidebar with tooltips, Chart.js resize, and localStorage
    const sidebar = document.getElementById('desktopSidebar');
    const sidebarToggle = document.getElementById('sidebarCollapseBtn');
    let sidebarTooltips = [];

    const syncSidebarTooltips = (isCollapsed) => {
        sidebarTooltips.forEach(t => t.dispose());
        sidebarTooltips = [];
        if (!isCollapsed || !sidebar || !window.bootstrap) return;

        sidebar.querySelectorAll('.ef-sidebar-link').forEach(el => {
            const label = el.getAttribute('title');
            if (label) {
                sidebarTooltips.push(new bootstrap.Tooltip(el, {
                    title: label,
                    placement: 'right',
                    trigger: 'hover',
                    container: 'body',
                }));
            }
        });
    };

    if (sidebar && sidebarToggle) {
        const applyInitial = () => {
            const collapsed = sidebar.classList.contains('is-collapsed');
            sidebarToggle.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
            sidebarToggle.classList.toggle('ef-sidebar-collapsed-btn', collapsed);
            syncSidebarTooltips(collapsed);
        };
        applyInitial();

        sidebarToggle.addEventListener('click', function () {
            sidebar.classList.toggle('is-collapsed');
            const collapsed = sidebar.classList.contains('is-collapsed');
            localStorage.setItem('ef_sidebar_collapsed', collapsed ? '1' : '0');
            sidebarToggle.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
            sidebarToggle.classList.toggle('ef-sidebar-collapsed-btn', collapsed);
            syncSidebarTooltips(collapsed);

            setTimeout(() => {
                window.dispatchEvent(new Event('resize'));
            }, 300);
        });
    }

    // 4b. Auto-close mobile offcanvas sidebar when a navigation link is clicked
    const mobileSidebarEl = document.getElementById('mobileSidebar');
    if (mobileSidebarEl && window.bootstrap) {
        mobileSidebarEl.querySelectorAll('a.ef-sidebar-link').forEach(link => {
            link.addEventListener('click', function () {
                const instance = bootstrap.Offcanvas.getInstance(mobileSidebarEl);
                if (instance) instance.hide();
            });
        });
    }

    // 5. Event card skeleton shimmer -> reveal transition
    const skeletonGrids = document.querySelectorAll('[data-skeleton-grid]');
    skeletonGrids.forEach(grid => {
        const skeletons = grid.querySelector('.ef-skeleton-layer');
        const content = grid.querySelector('.ef-content-layer');
        if (skeletons && content) {
            setTimeout(() => {
                skeletons.classList.add('d-none');
                content.classList.remove('d-none');
            }, prefersReducedMotion ? 0 : 180);
        }
    });

    // 6. Live ticket total calculator on event detail page
    const qtyInput = document.getElementById('id_quantity');
    const totalDisplay = document.getElementById('bookingTotalDisplay');
    if (qtyInput && totalDisplay) {
        const unitPrice = parseFloat(totalDisplay.dataset.unitPrice || '0');
        const updateTotal = () => {
            const qty = Math.max(1, parseInt(qtyInput.value || '1', 10));
            const total = qty * unitPrice;
            totalDisplay.textContent = total === 0 ? 'Free' : '$' + total.toFixed(2);
        };
        qtyInput.addEventListener('input', updateTotal);
        updateTotal();
    }

    // 7. Image upload preview on Create/Edit Event form
    const imageInput = document.getElementById('id_image');
    const imagePreview = document.getElementById('eventImagePreview');
    const imagePreviewWrap = document.getElementById('eventImagePreviewWrap');
    if (imageInput && imagePreview && imagePreviewWrap) {
        imageInput.addEventListener('change', function (e) {
            const file = e.target.files && e.target.files[0];
            if (file) {
                const reader = new FileReader();
                reader.onload = function (ev) {
                    imagePreview.src = ev.target.result;
                    imagePreviewWrap.classList.remove('d-none');
                };
                reader.readAsDataURL(file);
            }
        });
    }

    // 8. Auto-dismiss flash alerts after 6 seconds
    document.querySelectorAll('.alert.auto-dismiss').forEach(function (alertEl) {
        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
            bsAlert.close();
        }, 6000);
    });
});
