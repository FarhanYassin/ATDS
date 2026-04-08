/* ========================================
   ATDS - Theme Manager
   ======================================== */

(function () {
    const TRACK_WIDTH = 32; // Distance to translate (track width 64 - thumb 24 - padding * 2)

    // 1. Check local storage or system preference
    const savedTheme = localStorage.getItem('theme');
    const systemDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    const defaultTheme = savedTheme ? savedTheme : (systemDark ? 'dark' : 'light');

    // 2. Set initial theme
    document.documentElement.setAttribute('data-theme', defaultTheme);

    // 3. Toggle Function
    window.toggleTheme = function () {
        const currentTheme = document.documentElement.getAttribute('data-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';

        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);

        updateToggleUI(newTheme);
    };

    // 4. Update Toggle Button UI (Move Thumb and Swap Icons)
    function updateToggleUI(theme) {
        const toggles = document.querySelectorAll('.theme-toggle');
        toggles.forEach(toggle => {
            const thumb = toggle.querySelector('.toggle-thumb');
            const sunIcon = toggle.querySelector('.thumb-sun');
            const moonIcon = toggle.querySelector('.thumb-moon');

            if (theme === 'light') {
                // Move thumb to right
                thumb.style.transform = `translateX(${TRACK_WIDTH}px)`;

                // Show Moon in Thumb (Light Mode Active -> Thumb is Moon)
                // Wait, logic:
                // Dark Mode: Thumb is on LEFT (Dark). Thumb contains MOON? 
                // Let's match the user's React code logic:
                // isDark=true -> translate-0, bg-zinc-800. Thumb contains MOON.
                // isDark=false -> translate-x-8 (React), bg-gray-200. Thumb contains SUN.

                // My CSS: 
                // Light Mode (isDark=false): Translate RIGHT. Thumb should contain SUN (Active Mode).

                sunIcon.style.display = 'block';
                moonIcon.style.display = 'none';
            } else {
                // Move thumb to left
                thumb.style.transform = 'translateX(0)';

                // Dark Mode (isDark=true): Thumb contains MOON.
                sunIcon.style.display = 'none';
                moonIcon.style.display = 'block';
            }
        });
    }

    // 5. Initialize
    document.addEventListener('DOMContentLoaded', () => {
        updateToggleUI(document.documentElement.getAttribute('data-theme'));
    });
})();
