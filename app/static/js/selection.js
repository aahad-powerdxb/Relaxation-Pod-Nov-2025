// This script runs only on the selection page.

// --- Initialization ---
window.initSelectionPage = function() {
    // 1. Inactivity Timer Setup
    document.addEventListener('mousemove', resetInactivityTimer);
    document.addEventListener('keypress', resetInactivityTimer);
    document.addEventListener('click', resetInactivityTimer);
    document.addEventListener('touchstart', resetInactivityTimer);
    document.addEventListener('scroll', resetInactivityTimer);
    resetInactivityTimer(); // Start the initial timer

    // 2. Mode Selection Buttons
    document.querySelectorAll('.osc-send').forEach(btn => {
        btn.addEventListener('click', handleModeSelect);
    });

    // // 🚀 NEW: Load Lottie animation for each mode button
    // document.querySelectorAll('.osc-send.mode-button').forEach(btn => {
    //     const slug = btn.dataset.slug;
    //     window.loadLottieAnimation(slug);
    // });

    // 3. Back Button
    const backBtn = document.getElementById('back-btn');
    if (backBtn) {
        backBtn.addEventListener('click', handleCancelSelection);
    }
}
