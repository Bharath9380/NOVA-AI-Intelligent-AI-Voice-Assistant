// NOVA AI - Main JavaScript
// Chat functionality
function initChat() {
    const chatInput = document.querySelector('.chat-input');
    const sendBtn = document.querySelector('.send-btn');
    const chatMessages = document.querySelector('.chat-messages');

    // Let dedicated chat/conversations templates manage their own controls
    if (!chatInput || !sendBtn || !chatMessages || document.getElementById('generate-image-btn') || document.getElementById('conversations-page')) return;

    sendBtn.addEventListener('click', sendMessage);
    chatInput.addEventListener('keypress', function (e) {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
}

function initTheme() {
    const themeToggle = document.querySelector('.theme-toggle');
    const html = document.documentElement;
    const darkModeIcon = themeToggle.querySelector('.dark-mode-icon');
    const lightModeIcon = themeToggle.querySelector('.light-mode-icon');

    // Check for saved theme preference or system preference
    const savedTheme = localStorage.getItem('nova-theme');
    const systemTheme = window.matchMedia('(prefers-color-scheme: dark)').matches;

    if (savedTheme) {
        html.setAttribute('data-bs-theme', savedTheme);
    } else if (systemTheme) {
        html.setAttribute('data-bs-theme', 'dark');
    }

    themeToggle.addEventListener('click', () => {
        const currentTheme = html.getAttribute('data-bs-theme');
        const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
        html.setAttribute('data-bs-theme', newTheme);
        localStorage.setItem('nova-theme', newTheme);
        // Swap icons
        darkModeIcon.style.display = newTheme === 'dark' ? 'block' : 'none';
        lightModeIcon.style.display = newTheme === 'light' ? 'block' : 'none';
    });
}

function initSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const mainContent = document.querySelector('.main-content');

    // Check if sidebar should be collapsed on mobile
    if (window.innerWidth < 992) {
        sidebar.classList.add('d-none');
        mainContent.classList.add('col-12');
    }

    // Handle resize
    window.addEventListener('resize', function () {
        if (window.innerWidth < 992) {
            sidebar.classList.add('d-none');
            mainContent.classList.add('col-12');
        } else {
            sidebar.classList.remove('d-none');
            mainContent.classList.remove('col-12');
        }
    });
}

function initTooltips() {
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
}

function initPopovers() {
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });
}

function sendMessage(e) {
    const chatInput = document.querySelector('.chat-input');
    const message = chatInput.value.trim();
    const chatMessages = document.querySelector('.chat-messages');
    const sendingState = document.getElementById('sending-state');

    if (!chatInput || !message || !chatMessages) return;

    if (window.chatState.isSending) return;
    window.chatState.isSending = true;

    // Initialize session key
    if (!window.chatState.sessionKey) {
        window.chatState.sessionKey = getSessionKey();
    }

    // Hide input, show sending state
    chatInput.disabled = true;
    const sendBtn = document.querySelector('.send-btn');
    if (sendBtn) sendBtn.disabled = true;
    if (sendingState) sendingState.classList.remove('d-none');

    // Add user message to UI
    addUserMessage(message);

    // Clear input
    chatInput.value = '';

    // Send to API
    fetch('/accounts/chat-api/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCSRFToken()
        },
        body: JSON.stringify({
            message: message,
            model: window.chatState.currentModel,
            persona: window.chatState.currentPersona,
            conversation_id: window.chatState.conversationId,
            session_key: window.chatState.sessionKey
        })
    })
        .then(response => response.json())
        .then(data => {
            window.chatState.isSending = false;

            // Hide sending state
            if (sendingState) sendingState.classList.add('d-none');
            chatInput.disabled = false;
            if (sendBtn) sendBtn.disabled = false;

            if (data.success) {
                // Store conversation ID for future messages
                if (data.conversation_id) {
                    window.chatState.conversationId = data.conversation_id;
                }
                addAssistantMessage(data.response);
                // Update conversation title indicator
                console.log('Response received:', data.response.substring(0, 50) + '...');
            } else {
                showError(data.error || 'Unknown error occurred');
                // Keep the user message visible - just show error
                console.error('Chat API error:', data.error);
            }
        })
        .catch(error => {
            window.chatState.isSending = false;
            if (sendingState) sendingState.classList.add('d-none');
            chatInput.disabled = false;
            if (sendBtn) sendBtn.disabled = false;
            showError('Service unavailable. Please try again.');
            // Keep user message visible
            console.error('Chat API exception:', error);
        });

    if (e) e.preventDefault();
}

// Chat state
window.chatState = {
    currentModel: 'meta-llama/llama-3.2-3b-instruct',
    currentPersona: 'normal',
    isSending: false,
    conversationId: null,
    sessionKey: null
};

// Generate or retrieve session key for anonymous users
function getSessionKey() {
    let sessionKey = localStorage.getItem('nova-session-key');
    if (!sessionKey) {
        sessionKey = 'nova_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        localStorage.setItem('nova-session-key', sessionKey);
    }
    return sessionKey;
}

// CSRF token helper
function getCSRFToken() {
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]');
    return csrfToken ? csrfToken.value : '';
}

// Add user message to UI
function addUserMessage(message) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message-bubble user';
    messageDiv.innerHTML = `
        <div class="message-content">${message.replace(/&/g, '&').replace(/</g, '<').replace(/>/g, '>').replace(/\n/g, '<br>')}</div>
        <div class="message-time small text-secondary">${formatTime()}</div>
    `;
    document.getElementById('chat-messages').appendChild(messageDiv);
    document.getElementById('chat-messages').scrollIntoView({ behavior: 'smooth', block: 'end' });
}

// Add assistant message to UI
function addAssistantMessage(message) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message-bubble ai';
    messageDiv.innerHTML = `
        <div class="message-content">${message.replace(/&/g, '&').replace(/</g, '<').replace(/>/g, '>').replace(/\n/g, '<br>')}</div>
        <div class="message-time small text-secondary">${formatTime()}</div>
    `;
    document.getElementById('chat-messages').appendChild(messageDiv);
    document.getElementById('chat-messages').scrollIntoView({ behavior: 'smooth', block: 'end' });
}

// Show error notification
function showError(message) {
    const toastContainer = document.querySelector('.toast-container');
    if (!toastContainer) return;

    const toastBgClass = 'bg-danger';
    const iconClass = 'bi-x-circle-fill';

    const toastHtml = `
        <div class="toast" role="alert" aria-live="polite" aria-atomic="true">
            <div class="toast-header ${toastBgClass}">
                <strong class="me-auto">Error</strong>
                <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
            <div class="toast-body">
                ${message}
            </div>
        </div>
    `;
    toastContainer.innerHTML += toastHtml;
    const toastElement = toastContainer.lastElementChild;
    if (toastElement) {
        const newToast = new bootstrap.Toast(toastElement);
        newToast.show();
    }
}

// Format time
function formatTime() {
    return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

// Remove last user message from UI
function removeLastUserMessage() {
    const userMessages = document.querySelectorAll('.message-bubble.user');
    if (userMessages.length > 0) {
        userMessages[userMessages.length - 1].remove();
    }
}


// Helper: Show info message
function showInfo(message) {
    showToast('warning', message);
}

// Helper: Show toast notification

// Helper: Show toast notification
function showToast(type, message) {
    const toastContainer = document.querySelector(".toast-container");
    if (!toastContainer) return;

    const toastBgClass =
        type === "success"
            ? "bg-success"
            : type === "error"
                ? "bg-danger"
                : "bg-warning";
    const iconClass =
        type === "success"
            ? "bi-check-circle-fill"
            : type === "error"
                ? "bi-x-circle-fill"
                : "bi-exclamation-triangle-fill";

    const toastHtml = "";
    toastContainer.innerHTML += toastHtml;
    const toastElement = toastContainer.lastElementChild;
    if (toastElement) {
        const newToast = new bootstrap.Toast(toastElement);
        newToast.show();
    }
}

// Initialize system control on page load
function initSystemControl() {
    // Volume controls
    const volumeUpBtns = document.querySelectorAll(".volume-up");
    const volumeDownBtns = document.querySelectorAll(".volume-down");
    const volumeMuteBtns = document.querySelectorAll(".volume-mute");
    const volumeLevelDisplay = document.getElementById("volume-level");

    // Agent status
    const agentStatusBtn = document.querySelector(".agent-status-btn");

    // Screenshot
    const captureScreenshotBtn = document.querySelector(".capture-screenshot");
    const screenshotStatus = document.getElementById("screenshot-status");

    // App and folder controls
    const appNotepad = document.querySelector(".app-notepad");
    const appCalc = document.querySelector(".app-calc");
    const appPaint = document.querySelector(".app-paint");

    // Volume up
    volumeUpBtns.forEach(btn => {
        btn.addEventListener("click", function () {
            // Implement volume up logic
        });
    });

    // Volume down
    volumeDownBtns.forEach(btn => {
        btn.addEventListener("click", function () {
            // Implement volume down logic
        });
    });

    // Volume mute
    volumeMuteBtns.forEach(btn => {
        btn.addEventListener("click", function () {
            // Implement volume mute logic
        });
    });

    // Agent status
    if (agentStatusBtn) {
        agentStatusBtn.addEventListener("click", function () {
            // Implement agent status check
        });
    }

    // Screenshot
    if (captureScreenshotBtn) {
        captureScreenshotBtn.addEventListener("click", function () {
            if (confirm("Take a screenshot?")) {
                captureScreenshotBtn.click();
            }
        });
    }

    // Open Notepad
    if (appNotepad) {
        appNotepad.addEventListener("click", function () {
            // Implement notepad open
        });
    }

    // Open Calculator
    if (appCalc) {
        appCalc.addEventListener("click", function () {
            // Implement calculator open
        });
    }

    // Open Paint
    if (appPaint) {
        appPaint.addEventListener("click", function () {
            // Implement paint open
        });
    }
}

// Initialize all components on DOM load
document.addEventListener("DOMContentLoaded", function () {
    initTheme();
    initSidebar();
    initTooltips();
    initPopovers();
    initChat();
    initSystemControl();
});

// Voice Command Helper
function handleVoiceCommand(text) {
    if (!text) return false;
    const lower = text.toLowerCase().trim();

    // Volume up
    if (lower.includes('volume up') || lower.includes('increase volume')) {
        // Trigger volume up button click
        const volUpBtn = document.querySelector('.volume-up');
        if (volUpBtn) volUpBtn.click();
        return true;
    }
    // Volume down
    if (lower.includes('volume down') || lower.includes('decrease volume')) {
        const volDownBtn = document.querySelector('.volume-down');
        if (volDownBtn) volDownBtn.click();
        return true;
    }
    // Mute
    if (lower.includes('mute') || lower.includes('unmute')) {
        const muteBtn = document.querySelector('.volume-mute');
        if (muteBtn) muteBtn.click();
        return true;
    }
    // Open Notepad
    if (lower.includes('open notepad') || lower.openNotepad) {
        const notepadBtn = document.querySelector('.app-notepad');
        if (notepadBtn) notepadBtn.click();
        return true;
    }
    // Open Calculator
    if (lower.includes('open calculator') || lower.includes('open calc')) {
        const calcBtn = document.querySelector('.app-calc');
        if (calcBtn) calcBtn.click();
        return true;
    }
    // Open Paint
    if (lower.includes('open paint')) {
        const paintBtn = document.querySelector('.app-paint');
        if (paintBtn) paintBtn.click();
        return true;
    }
    // Take screenshot
    if (lower.includes('take screenshot')) {
        const captureBtn = document.querySelector('.capture-screenshot');
        if (captureBtn) {
            if (confirm('Take a screenshot?')) {
                captureBtn.click();
            }
        }
        return true;
    }
    // Check agent status
    if (lower.includes('agent status') || lower.includes('check agent')) {
        const statusBtn = document.querySelector('.agent-status-btn');
        if (statusBtn) statusBtn.click();
        return true;
    }

    return false; // Unknown command
}

// Initialize voice command on DOM load
document.addEventListener('DOMContentLoaded', function () {
    // Voice commands can be triggered from the dashboard interface
});
