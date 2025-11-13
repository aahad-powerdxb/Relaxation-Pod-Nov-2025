// This script runs only on the session page.

// --- Initialization ---
window.initSessionPage = function() {
    // 1. Attach back button handler
    const backBtn = document.getElementById('back-btn');
    if (backBtn) {
        backBtn.addEventListener('click', handleCancelSession);
    }

    // 2. Start listening for SSE events
    setupSSEListener();
}