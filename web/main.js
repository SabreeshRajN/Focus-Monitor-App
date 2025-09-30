document.addEventListener('DOMContentLoaded', () => {
    // --- UI Elements ---
    const startBtn = document.getElementById('start-btn');
    const stopBtn = document.getElementById('stop-btn');
    const timeDisplay = document.getElementById('time-display');
    const modeLabel = document.getElementById('mode-label');
    const alertPopup = document.getElementById('alert-popup');
    const timerPopup = document.getElementById('timer-popup');
    const closeAlertBtn = document.getElementById('close-alert-btn');
    const closeTimerBtn = document.getElementById('close-timer-btn');
    const timerModeToggle = document.getElementById('timer-mode');
    const stopwatchModeToggle = document.getElementById('stopwatch-mode');
    const minutesInput = document.getElementById('minutes-input');
    const timerInputContainer = document.getElementById('timer-input-container');
    const videoFeed = document.getElementById('video-feed');
    const loadingIndicator = document.getElementById('loading-indicator');

    // --- State Variables ---
    let mode = 'timer';
    let timerInterval;
    let timerState = 'stopped'; // 'stopped', 'running', 'paused'
    let timerSeconds = parseInt(minutesInput.value) * 60;
    let stopwatchSeconds = 0;

    // --- Helper Functions ---
    function formatTime(seconds) {
        const mins = Math.floor(seconds / 60);
        const secs = seconds % 60;
        return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
    }

    function updateDisplay() {
        if (mode === 'timer') {
            timeDisplay.textContent = formatTime(timerSeconds);
            modeLabel.textContent = 'FOCUS TIMER';
        } else {
            timeDisplay.textContent = formatTime(stopwatchSeconds);
            modeLabel.textContent = 'FOCUS STOPWATCH';
        }
    }
    
    function resetTimerFromInput() {
        const userMinutes = parseInt(minutesInput.value);
        if (isNaN(userMinutes) || userMinutes < 1) {
            minutesInput.value = 1;
        }
        timerSeconds = parseInt(minutesInput.value) * 60;
        updateDisplay();
    }

    // --- Core Logic Functions ---
    function start() {
        if (timerState === 'running') return;

        if (timerState === 'stopped' && mode === 'timer') {
            resetTimerFromInput();
        }
        
        timerState = 'running';
        startBtn.textContent = 'PAUSE';
        minutesInput.disabled = true;

        timerInterval = setInterval(() => {
            if (mode === 'timer') {
                timerSeconds--;
                if (timerSeconds < 0) {
                    if (window.eel) eel.play_timer_sound()();
                    showTimerPopup();
                    stop(); 
                }
            } else {
                stopwatchSeconds++;
            }
            updateDisplay();
        }, 1000);
    }

    function pause() {
        if (timerState !== 'running') return;
        timerState = 'paused';
        clearInterval(timerInterval);
        startBtn.textContent = 'RESUME';
    }

    function stop() {
        timerState = 'stopped';
        clearInterval(timerInterval);
        stopwatchSeconds = 0;
        startBtn.textContent = 'START';
        minutesInput.disabled = false;
        resetTimerFromInput();
    }

    // --- Event Listeners ---
    timerModeToggle.addEventListener('change', () => {
        mode = 'timer';
        timerInputContainer.classList.remove('hidden');
        stop();
    });

    stopwatchModeToggle.addEventListener('change', () => {
        mode = 'stopwatch';
        timerInputContainer.classList.add('hidden');
        stop();
    });
    
    minutesInput.addEventListener('change', () => {
        if (timerState === 'stopped') {
            resetTimerFromInput();
        }
    });

    startBtn.addEventListener('click', () => {
        if (timerState === 'running') {
            pause();
        } else {
            start();
        }
    });

    stopBtn.addEventListener('click', stop);

    closeAlertBtn.addEventListener('click', () => {
        alertPopup.classList.add('hidden');
        if (window.eel) {
            eel.stop_all_sounds()();
        }
        if (timerState === 'paused') {
            start();
        }
    });

    closeTimerBtn.addEventListener('click', () => {
        timerPopup.classList.add('hidden');
        if (window.eel) {
            eel.stop_all_sounds()();
        }
    });
    
    window.addEventListener('beforeunload', () => {
        if (window.eel) {
            eel.stop_monitoring()(); // Call Python to stop the thread cleanly
        }
    });

    // --- Exposed Functions for Python to Call ---
    function showAlert() {
        alertPopup.classList.remove('hidden');
        if (timerState === 'running') {
            pause();
        }
    }
    
    function showTimerPopup() {
        timerPopup.classList.remove('hidden');
    }
    
    function updateVideoFeed(base64Image) {
        videoFeed.src = `data:image/jpeg;base64,${base64Image}`;
    }

    function hideLoadingIndicator() {
        loadingIndicator.classList.add('hidden');
        videoFeed.style.opacity = '1';
    }

    if (window.eel) {
        eel.expose(showAlert, 'show_alert_js');
        eel.expose(updateVideoFeed, 'update_video_feed');
        eel.expose(hideLoadingIndicator, 'hide_loading_indicator');
    }

    // --- Initial Setup ---
    updateDisplay();

    // Automatically start monitoring when the page loads
    loadingIndicator.classList.remove('hidden');
    videoFeed.style.opacity = '0.5';
    if (window.eel) {
        eel.start_monitoring()();
    }
});