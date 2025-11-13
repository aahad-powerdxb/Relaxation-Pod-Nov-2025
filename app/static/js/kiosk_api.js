(function() {
    /**
     * Forces the viewport to recalculate when the app returns from background.
     * This fixes dimension squishing issues common in WKWebView.
     */
    function stabilizeViewport() {
        console.log("App resumed. Forcing viewport recalculation...");
        
        // 1. Force a repaint and dimension refresh
        document.body.style.display = 'none';
        document.body.offsetHeight; // Trigger reflow
        document.body.style.display = '';

        // 2. Dispatch a resize event to trigger all listeners and CSS rules
        window.dispatchEvent(new Event('resize'));
    }

    // Attach listeners for app resume events (iOS/Android):
    window.addEventListener('pageshow', stabilizeViewport);
    window.addEventListener('focus', stabilizeViewport); 
    
    // The standard visibility change listener works well in native wrappers
    document.addEventListener('visibilitychange', () => {
        if (document.visibilityState === 'visible') {
            stabilizeViewport();
        }
    });
})();

// A global object to cache the OSC command mapping fetched from the backend.
let OSC_COMMANDS = {}; 

/**
 * Fetches and caches the OSC command mapping from the backend.
 */
async function loadOscCommands() {
    // Check if API_URLS is available (set by base.html)
    if (typeof API_URLS === 'undefined' || !API_URLS.oscCommands) {
        console.error('API_URLS not found. Check base.html for the Jinja template block.');
        return;
    }
    
    // Check if commands are already loaded and not empty
    if (Object.keys(OSC_COMMANDS).length > 0) {
        return; 
    }
    
    try {
        // Use the globally injected URL
        const r = await fetch(API_URLS.oscCommands);
        if (r.ok) {
            OSC_COMMANDS = await r.json();
        } else {
            console.warn('Failed to load OSC commands', r.status);
        }
    } catch (err) {
        console.error('Failed to load OSC commands', err);
    }
}


/**
 * Sends an OSC command to the backend's async API endpoint.
 * @param {string} addressOrKey - Either a direct OSC address (e.g., '/reset') 
 * or a command key (e.g., 'cancel_session') 
 * @param {Array<any>} args - The arguments to send with the OSC message.
 */
async function sendOsc(addressOrKey, args = []) {
    // Check for required URL
    if (typeof API_URLS === 'undefined' || !API_URLS.oscSendAsync) {
        console.error('API_URLS not found or missing oscSendAsync URL.');
        return;
    }
    
    // Ensure commands are loaded before trying to resolve an address key
    if (Object.keys(OSC_COMMANDS).length === 0) {
        await loadOscCommands();
    }
    
    let address = addressOrKey;
    // Look up the address if a key is provided and found in the map
    if (OSC_COMMANDS && OSC_COMMANDS[addressOrKey] && OSC_COMMANDS[addressOrKey].address) {
        address = OSC_COMMANDS[addressOrKey].address;
    }
    
    try {
        // Use the globally injected URL
        const res = await fetch(API_URLS.oscSendAsync, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ address: address, args: args })
        });
        
        if (!res.ok) {
            const text = await res.text();
            console.error('OSC send failed', res.status, text);
            // Throw an error to be caught by the calling function (e.g., in selection.html)
            throw new Error(`OSC API Error: ${res.status} ${text}`); 
        } else {
            const data = await res.json();
            console.debug('OSC send accepted', data);
            return data; 
        }
    } catch (err) {
        console.error('OSC send error', err);
        throw err; // Re-throw for upstream error handling
    }
}
// -------------------------------------
//      Utilities for start page
// -------------------------------------

// Determine language from the key and set it on the server
window.setLanguage = async function (lang) {
    try {
        await fetch('/api/set-language', { 
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ lang: lang })
        });
    } catch (err) {
        console.error('Failed to set language', err);
    }
}

// Logic for handling the start buttons click, including transitions
window.handleStartClick = async function (ev) {
    console.log("Start button clicked.");
    const key = ev.currentTarget.id === 'start-btn-ar' ? 'navigate_selection_arabic' : 'navigate_selection';
    const arg = ev.currentTarget.id === 'start-btn-ar' ? 2 : 1;

    const btn = document.getElementById('start-btn');
    const btnAr = document.getElementById('start-btn-ar');

    let started = false;
    if (started) return;
    started = true;

    // Disable and fade logic remains here...
    if (btn) btn.disabled = true;
    if (btnAr) btnAr.disabled = true;
    if (btn) btn.classList.add('fade-out');
    if (btnAr) btnAr.classList.add('fade-out');

    const removeBoth = () => {
        if (btn && btn.parentNode) btn.parentNode.removeChild(btn);
        if (btnAr && btnAr.parentNode) btnAr.parentNode.removeChild(btnAr);
    };

    let removed = false;
    let fallbackTimer = null;
    const onEndOnce = () => {
        if (removed) return;
        removed = true;
        if (btn) btn.removeEventListener('transitionend', onEndOnce);
        if (btnAr) btnAr.removeEventListener('transitionend', onEndOnce);
        removeBoth();
        if (fallbackTimer) clearTimeout(fallbackTimer);
    };
    
    if (btn) btn.addEventListener('transitionend', onEndOnce);
    if (btnAr) btnAr.addEventListener('transitionend', onEndOnce);

    fallbackTimer = setTimeout(onEndOnce, 550); 

    const lang = (key === 'navigate_selection_arabic') ? 'ar' : 'en';
    await window.setLanguage(lang);

    try {
        await window.sendOsc(key, [arg]);
    } catch (err) {
        console.error('Error sending OSC on start', err);
    }

    // 3. 💥 CRITICAL FIX: Direct Client-Side Navigation 💥
    // Navigate immediately to the selection page using AJAX loadPage()
        window.loadPage(window.API_URLS.selectionPageUrl);
    }

    // -------------------------------------
    //      Utilities for selection page
    // -------------------------------------

    // --- Global Inactivity Timer Logic ---
    window.INACTIVITY_TIMEOUT = 50000;
    window.inactivityTimer = null;
    window.stringToNumberMap = {
        "ground": 1,
        "boost": 2,
        "calm": 3 
    };

    /** Sends reset OSC command and navigates to the start page. Utility function. */
    window.sendOscAndReturnToStart = async function() {
        console.log("Inactivity detected. Sending reset and navigating to start.");
        await window.sendOsc('cancel_selection'); 
        window.loadPage(window.API_URLS.startPageUrl); 
    }

    window.selectionActivityHandler = function(e) {
        // This calls the timer reset utility function
        window.resetInactivityTimer();
    };

    /** Resets inactivity timer. Utility function. */
    window.resetInactivityTimer = function() {
        if (window.inactivityTimer) {
            clearTimeout(window.inactivityTimer);
        }
        // sendOscAndReturnToStart must be defined globally before this is run
        window.inactivityTimer = setTimeout(window.sendOscAndReturnToStart, window.INACTIVITY_TIMEOUT);
    }

    // --- Event Handlers ---

    /** Handles click on back button. Utility function. */
    window.handleCancelSelection = async function(ev) {
        const btn = ev.currentTarget;
        btn.disabled = true;

        try {
            await window.sendOsc('cancel_selection');
            window.loadPage(window.API_URLS.startPageUrl);
        } catch (err) {
            console.error('Error handling back action', err);
            btn.disabled = false;
        }
    }

    /** Handles click on mode selection buttons. Utility function. */
    window.handleModeSelect = function(ev) {
        const btn = ev.currentTarget;
        const slug = btn.dataset.slug;
        const key = btn.dataset.oscKey;
        
        btn.disabled = true;

        setTimeout(async () => {
            try {
                let mappedPodMode = window.stringToNumberMap[slug];
                const data = await window.sendOsc(key, [mappedPodMode]); 
                
                if (data && data.accepted) {
                    const sessionUrl = `${window.API_URLS.sessionPageUrl}?slug=${encodeURIComponent(slug)}`;
                    window.loadPage(sessionUrl);
                }
            } catch (err) {
                console.error('Mode selection failed', err);
                btn.disabled = false;
            }
        }, 50);
    }

    // -------------------------------------
    //      Utilities for session page
    // -------------------------------------

    /** Handles click on the session back button. Utility function. */
    window.handleCancelSession = async function(ev) {
        const btn = ev.currentTarget;
        btn.disabled = true;

        try {
            await window.sendOsc('cancel_session');
            window.loadPage(window.API_URLS.selectionPageUrl);
    } catch (err) {
        console.error('Error handling back action', err);
        btn.disabled = false;
    }
}

/** Sets up the Server-Sent Events (SSE) listener. Utility function. */
window.setupSSEListener = function() {
    // We must ensure only one listener is active.
    if (window.sse_event_source) {
        window.sse_event_source.close();
    }
    
    const evt = new EventSource(window.API_URLS.sseEventsUrl);
    window.sse_event_source = evt;

    evt.onmessage = function(e) {
        try {
            const payload = JSON.parse(e.data);
            if (payload.action === 'navigate' && payload.target === 'selection') {
                console.log('SSE: Navigating back to selection page.');
                window.loadPage(window.API_URLS.selectionPageUrl);
            }
        } catch (err) {
            console.error('Bad SSE event', err);
        }
    };
}

// /**
//  * Loads the Lottie JSON animation into a specified container, destroying any previous instance.
//  * @param {string} slug - The mode slug (e.g., 'ground', 'boost').
//  */
// window.loadLottieAnimation = function (slug) {
//     const containerId = `lottie-${slug}`;
//     const animationContainer = document.getElementById(containerId);

//     if (animationContainer) {
//         // 💥 FIX 1: DESTROY OLD INSTANCE 💥
//         // Check if an instance was stored on the container and destroy it
//         if (animationContainer.lottieInstance) {
//             animationContainer.lottieInstance.destroy(); // Clears memory and removes handlers
//             animationContainer.lottieInstance = null;
//         }
        
//         // Define the animation properties
//         const animation = lottie.loadAnimation({
//             container: animationContainer, 
//             renderer: 'svg', 
//             loop: true, 
//             autoplay: true,
//             // Ensure you use the correct path to the local JSON file
//             path: `{{ url_for('static', filename='assets/lotties/' + slug + '.json') }}` 
//         });

//         // 💥 FIX 2: STORE NEW INSTANCE 💥
//         // Store the new instance for future teardown
//         animationContainer.lottieInstance = animation;
//     }
// };

// 💥 CRITICAL NEW: Initialization Registry 💥
// This object holds all the page-specific setup functions.
window.PageInitializers = {
    // --- START PAGE INITIALIZATION ---
    // Contains logic that needs to run ONLY when the Start Page is active.
    'initStartPage': function() {
        console.log("Start page initialized.");
        // 1. Start listening for SSE events (Calls the global utility)
        window.setupSSEListener();
        
        // 2. Attach Start button handlers (Handles the unique button logic)
        const btn = document.getElementById('start-btn');
        const btnAr = document.getElementById('start-btn-ar');
        if (btn) btn.addEventListener('click', window.handleStartClick);
        if (btnAr) btnAr.addEventListener('click', window.handleStartClick);
    },

    // --- START PAGE TEARDOWN ---
    'teardownStartPage': function() {
        console.log("Teardown: Clearing Start Page resources.");
        // Close SSE connection, as start page uses it for general events
        if (window.sse_event_source) {
            window.sse_event_source.close();
            window.sse_event_source = null;
        }
    },

    // --- SELECTION PAGE INITIALIZATION ---
    'initSelectionPage': function() {
        console.log("Selection page initialized.");

        // 1. Inactivity Timer Setup (Calls global timer utilities)
        document.addEventListener('mousemove', selectionActivityHandler);
        document.addEventListener('keypress', selectionActivityHandler);
        document.addEventListener('click', selectionActivityHandler);
        document.addEventListener('touchstart', selectionActivityHandler);
        document.addEventListener('scroll', selectionActivityHandler);
        window.resetInactivityTimer(); // Start the initial timer

        // 2. Mode Selection Buttons
        document.querySelectorAll('.osc-send').forEach(btn => {
            btn.addEventListener('click', handleModeSelect);
        });

        // 3. Back Button
        const backBtn = document.getElementById('back-btn');
        if (backBtn) {
            backBtn.addEventListener('click', handleCancelSelection);
        }
    },

    // --- SELECTION PAGE TEARDOWN ---
    'teardownSelectionPage': function() {
        console.log("Teardown: Clearing Selection Page timer.");
        // 1. Clear the Inactivity Timer
        if (window.inactivityTimer) {
            clearTimeout(window.inactivityTimer);
            window.inactivityTimer = null;
        }

        // 💥 CRITICAL FIX: Explicitly remove all document listeners 💥
        document.removeEventListener('mousemove', window.selectionActivityHandler);
        document.removeEventListener('keypress', window.selectionActivityHandler);
        document.removeEventListener('click', window.selectionActivityHandler);
        document.removeEventListener('touchstart', window.selectionActivityHandler);
        document.removeEventListener('scroll', window.selectionActivityHandler);
    },
    
    // --- SESSION PAGE INITIALIZATION ---
    'initSessionPage': function() {
        console.log("Session page initialized.");
        // 1. Attach back button handler
        const backBtn = document.getElementById('back-btn');
        if (backBtn) {
            backBtn.addEventListener('click', handleCancelSession);
        }

        // 2. Start listening for SSE events
        setupSSEListener();
    },

    // --- SESSION PAGE TEARDOWN ---
    'teardownSessionPage': function() {
        console.log("Teardown: Closing Session Page SSE connection.");
        // Close the Server-Sent Events connection
        if (window.sse_event_source) {
            window.sse_event_source.close();
            window.sse_event_source = null;
        }
    }
};

// Helper to determine the current page key from the path
const getCurrentPageKey = function(pathname) {
    if (pathname.includes("selection")) {
        return 'SelectionPage';
    } else if (pathname.includes("session")) {
        return 'SessionPage';
    } else if (pathname.includes("start") || pathname === '/') {
        return 'StartPage';
    }
    return null;
};

/**
 * Utility function to pause execution for a given time.
 * @param {number} ms - time in milliseconds.
 */
window.delay = function(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// Define the duration globally for synchronization
const TRANSITION_DURATION = 1000; // 350ms for a smooth, noticeable fade

/**
 * Loads page content via AJAX and replaces the inner content of the #page-content div,
 * preventing full page reload and preserving the animated background.
 * * NOTE: This function assumes that the main swappable content is wrapped in a 
 * div with the ID #page-content on the current page and in the fetched HTML.
 * * @param {string} url - The URL of the page to load (e.g., API_URLS.selectionPageUrl).
 */
window.loadPage = async function (url) {
    // IMPORTANT: Define the transition duration locally inside the function scope if TRANSITION_DURATION 
    // is defined outside as a const.
    const DURATION = TRANSITION_DURATION; 
    
    // Target the element that holds the swappable content
    const container = document.querySelector('#page-content');

    // ----------------------------------------------------
    // --- Step 1: FADE OUT OLD CONTENT ---
    // ----------------------------------------------------
    if (container) {
        // 💥 CRITICAL FIX: Disable ALL pointer events immediately 💥
        container.style.pointerEvents = 'none';
        // Trigger CSS transition to fade the current content out
        container.style.opacity = 0; 
        // Wait for the fade-out (350ms) before proceeding
        await window.delay(DURATION); 
    }

    try {
        const response = await fetch(url);
        
        if (!response.ok) {
            // If AJAX fails, immediately restore opacity and fallback
            if (container) {
                container.style.opacity = 1;
                container.style.pointerEvents = 'auto';
            }
            console.error(`AJAX failed (${response.status}). Falling back to full load.`);
            window.location.href = url;
            return;
        }

        // --- Step 2: TEARDOWN CURRENT PAGE RESOURCES (Executed while faded out) ---
        const currentUrlPath = window.location.pathname;
        const currentPageKey = getCurrentPageKey(currentUrlPath);
        
        if (currentPageKey) {
            const teardownFunctionName = `teardown${currentPageKey}`;
            if (typeof window.PageInitializers[teardownFunctionName] === 'function') {
                 window.PageInitializers[teardownFunctionName]();
            }
        }
        
        // --- Step 3: SWAP CONTENT (Instantaneous) ---
        const html = await response.text();
        const parser = new DOMParser();
        const doc = parser.parseFromString(html, 'text/html');
        
        const newContentContainer = doc.querySelector('#page-content');
        if (!newContentContainer) {
             console.error("AJAX Error: Could not find new #page-content in fetched HTML.");
             if (container) {
                container.style.opacity = 1; // Restore old opacity before full load
                container.style.pointerEvents = 'auto';
             }
             window.location.href = url; 
             return;
        }

        // Replace the old content with the new HTML
        container.innerHTML = newContentContainer.innerHTML;

        // --- Step 4: INITIALIZE NEW PAGE & FADE IN ---
        
        // Ensure opacity is 0 right after the swap, ready for the fade-in
        container.style.opacity = 0; 
        
        // Initialize the new page (attaches event handlers)
        const fullURL = new URL(url, document.baseURI);
        const urlPath = fullURL.pathname;
        let initFunctionName = null;
        
        // ... (Logic to determine initFunctionName based on urlPath remains) ...
        if (urlPath.includes("selection")) {
            initFunctionName = 'initSelectionPage';
        } else if (urlPath.includes("session")) {
            initFunctionName = 'initSessionPage';
        } else if (urlPath.includes("start") || urlPath === '/') {
            initFunctionName = 'initStartPage';
        }
        
        // Execute the Initialization Function
        if (initFunctionName && typeof window.PageInitializers[initFunctionName] === 'function') {
            window.PageInitializers[initFunctionName](); 
        }

        // Allow a tiny moment for the browser to register the new DOM and opacity=0 state
        await window.delay(10); 
        
        // Trigger fade-in
        container.style.opacity = 1; 

        // 💥 CRITICAL FIX: Re-enable ALL pointer events 💥
        container.style.pointerEvents = 'auto';
        
        // --- Step 5: Update History ---
        window.history.pushState({}, '', fullURL.toString());

    } catch (error) {
        // On ANY unhandled error, ensure input is restored before fallback
        if (container) {
            container.style.pointerEvents = 'auto';
            container.style.opacity = 1;
        }
        console.error('AJAX navigation failed:', error);
        window.location.href = url; // Fallback to full load
    }
};

// Export the functions to make them globally accessible in the browser
window.sendOsc = sendOsc;
window.loadOscCommands = loadOscCommands;
window.loadPage = loadPage;
window.OSC_COMMANDS = OSC_COMMANDS;