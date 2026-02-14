// Popup script - Main UI logic

let currentArticle = null;
let currentTab = null;

// Initialize popup
document.addEventListener('DOMContentLoaded', async () => {
    // Get current tab
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    currentTab = tab;
    
    // Load settings
    const { settings } = await chrome.storage.sync.get(['settings']);
    
    // Set engine from settings
    if (settings && settings.defaultEngine) {
        document.getElementById('engine-select').value = settings.defaultEngine;
    }
    
    // Check connection
    checkConnection();
    
    // Extract article from current page
    extractArticle();
    
    // Setup event listeners
    setupEventListeners();
});

/**
 * Setup event listeners
 */
function setupEventListeners() {
    document.getElementById('convert-btn').addEventListener('click', handleConvert);
    document.getElementById('settings-btn').addEventListener('click', openSettings);
    document.getElementById('retry-btn').addEventListener('click', handleConvert);
}

/**
 * Extract article from current tab
 */
async function extractArticle() {
    try {
        showStatus('info', '📖 Extracting article...');
        
        const response = await chrome.tabs.sendMessage(currentTab.id, {
            action: 'extractArticle'
        });
        
        if (response.success) {
            currentArticle = response.data;
            displayArticle(currentArticle);
            hideStatus();
        } else {
            showError('Failed to extract article: ' + response.error);
        }
    } catch (error) {
        console.error('Extract error:', error);
        
        // Fallback to basic info
        currentArticle = {
            title: currentTab.title,
            url: currentTab.url,
            content: ''
        };
        displayArticle(currentArticle);
        hideStatus();
    }
}

/**
 * Display article information
 */
function displayArticle(article) {
    document.getElementById('article-title').value = article.title;
    document.getElementById('article-url').textContent = article.url;
    
    // Enable convert button
    document.getElementById('convert-btn').disabled = false;
}

/**
 * Handle convert button click
 */
async function handleConvert() {
    const title = document.getElementById('article-title').value;
    const engine = document.getElementById('engine-select').value;
    
    if (!title) {
        showError('Please enter a title for the article');
        return;
    }
    
    // Disable button and show progress
    document.getElementById('convert-btn').disabled = true;
    hideError();
    hideSuccess();
    showProgress('Sending to TextReader...');
    
    try {
        const response = await chrome.runtime.sendMessage({
            action: 'convertArticle',
            data: {
                ...currentArticle,
                title: title,
                engine: engine
            }
        });
        
        if (response.success) {
            hideProgress();
            showSuccess(response.jobId, response.apiUrl);
        } else {
            hideProgress();
            showError(response.error || 'Failed to convert article');
            document.getElementById('convert-btn').disabled = false;
        }
    } catch (error) {
        console.error('Convert error:', error);
        hideProgress();
        showError('Error: ' + error.message);
        document.getElementById('convert-btn').disabled = false;
    }
}

/**
 * Check connection to TextReader API
 */
async function checkConnection() {
    const dot = document.getElementById('connection-dot');
    const text = document.getElementById('connection-text');
    
    dot.classList.remove('connected', 'disconnected');
    text.textContent = 'Checking connection...';
    
    try {
        const response = await chrome.runtime.sendMessage({
            action: 'checkConnection'
        });
        
        if (response.connected) {
            dot.classList.add('connected');
            text.textContent = 'Connected to TextReader';
        } else {
            dot.classList.add('disconnected');
            text.textContent = 'Not connected: ' + (response.error || 'Unknown error');
        }
    } catch (error) {
        dot.classList.add('disconnected');
        text.textContent = 'Connection error';
    }
}

/**
 * Open settings page
 */
function openSettings() {
    chrome.runtime.openOptionsPage();
}

/**
 * Show status message
 */
function showStatus(type, message) {
    const status = document.getElementById('status');
    status.className = `status ${type}`;
    document.getElementById('status-message').textContent = message;
    status.classList.remove('hidden');
}

/**
 * Hide status message
 */
function hideStatus() {
    document.getElementById('status').classList.add('hidden');
}

/**
 * Show progress
 */
function showProgress(message) {
    document.getElementById('progress-text').textContent = message;
    document.getElementById('progress').classList.remove('hidden');
    
    // Animate progress bar
    const fill = document.getElementById('progress-fill');
    fill.style.width = '0%';
    setTimeout(() => fill.style.width = '90%', 100);
}

/**
 * Hide progress
 */
function hideProgress() {
    document.getElementById('progress').classList.add('hidden');
}

/**
 * Show error
 */
function showError(message) {
    document.getElementById('error-message').textContent = message;
    document.getElementById('error').classList.remove('hidden');
}

/**
 * Hide error
 */
function hideError() {
    document.getElementById('error').classList.add('hidden');
}

/**
 * Show success
 */
function showSuccess(jobId, apiUrl) {
    document.getElementById('job-id').textContent = jobId;
    
    const viewJobLink = document.getElementById('view-job');
    viewJobLink.href = `${apiUrl}/api/jobs/${jobId}`;
    
    document.getElementById('success').classList.remove('hidden');
}

/**
 * Hide success
 */
function hideSuccess() {
    document.getElementById('success').classList.add('hidden');
}
