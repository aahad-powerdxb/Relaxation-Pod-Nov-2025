// This script runs only on the start page.

// --- Initialization ---
window.initStartPage = function() {
    // 1. Start listening for SSE events
    setupSSEListener();
    
    // 2. Attach Start button handlers
    const btn = document.getElementById('start-btn');
    const btnAr = document.getElementById('start-btn-ar');
    if (btn) btn.addEventListener('click', handleStartClick);
    if (btnAr) btnAr.addEventListener('click', handleStartClick);
}
