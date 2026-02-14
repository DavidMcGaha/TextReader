// Options page script

const DEFAULT_SETTINGS = {
    apiUrl: 'http://localhost:5000',
    apiKey: '',
    defaultEngine: 'gtts',
    autoDetect: true
};

// Load settings on page load
document.addEventListener('DOMContentLoaded', () => {
    loadSettings();
    setupEventListeners();
});

/**
 * Setup event listeners
 */
function setupEventListeners() {
    document.getElementById('save-btn').addEventListener('click', saveSettings);
    document.getElementById('reset-btn').addEventListener('click', resetSettings);
    document.getElementById('test-connection-btn').addEventListener('click', testConnection);
    document.getElementById('show-key-btn').addEventListener('click', toggleKeyVisibility);
    document.getElementById('open-dashboard').addEventListener('click', openDashboard);
}

/**
 * Load settings from storage
 */
async function loadSettings() {
    try {
        const { settings } = await chrome.storage.sync.get(['settings']);
        const currentSettings = settings || DEFAULT_SETTINGS;
        
        document.getElementById('api-url').value = currentSettings.apiUrl;
        document.getElementById('api-key').value = currentSettings.apiKey;
        document.getElementById('default-engine').value = currentSettings.defaultEngine;
        document.getElementById('auto-detect').checked = currentSettings.autoDetect;
    } catch (error) {
        console.error('Error loading settings:', error);
        showStatus('error', 'Failed to load settings');
    }
}

/**
 * Save settings to storage
 */
async function saveSettings() {
    try {
        const settings = {
            apiUrl: document.getElementById('api-url').value.trim(),
            apiKey: document.getElementById('api-key').value.trim(),
            defaultEngine: document.getElementById('default-engine').value,
            autoDetect: document.getElementById('auto-detect').checked
        };
        
        // Validate API URL
        if (!settings.apiUrl) {
            showStatus('error', 'API URL is required');
            return;
        }
        
        // Remove trailing slash
        if (settings.apiUrl.endsWith('/')) {
            settings.apiUrl = settings.apiUrl.slice(0, -1);
        }
        
        await chrome.storage.sync.set({ settings });
        showStatus('success', 'Settings saved successfully!');
        
        // Hide status after 3 seconds
        setTimeout(() => {
            document.getElementById('save-status').classList.add('hidden');
        }, 3000);
        
    } catch (error) {
        console.error('Error saving settings:', error);
        showStatus('error', 'Failed to save settings');
    }
}

/**
 * Reset settings to defaults
 */
async function resetSettings() {
    if (confirm('Reset all settings to defaults?')) {
        try {
            await chrome.storage.sync.set({ settings: DEFAULT_SETTINGS });
            loadSettings();
            showStatus('success', 'Settings reset to defaults');
        } catch (error) {
            console.error('Error resetting settings:', error);
            showStatus('error', 'Failed to reset settings');
        }
    }
}

/**
 * Test connection to API
 */
async function testConnection() {
    const resultDiv = document.getElementById('connection-result');
    const apiUrl = document.getElementById('api-url').value.trim();
    
    if (!apiUrl) {
        resultDiv.textContent = 'Please enter an API URL';
        resultDiv.className = 'result error';
        resultDiv.classList.remove('hidden');
        return;
    }
    
    resultDiv.textContent = 'Testing connection...';
    resultDiv.className = 'result';
    resultDiv.classList.remove('hidden');
    
    try {
        const response = await fetch(`${apiUrl}/api/health`, {
            method: 'GET',
            headers: { 'Content-Type': 'application/json' }
        });
        
        if (response.ok) {
            const data = await response.json();
            resultDiv.textContent = '✓ Connection successful! Server is running.';
            resultDiv.className = 'result success';
        } else {
            resultDiv.textContent = `✗ Connection failed: HTTP ${response.status}`;
            resultDiv.className = 'result error';
        }
    } catch (error) {
        resultDiv.textContent = `✗ Connection failed: ${error.message}`;
        resultDiv.className = 'result error';
    }
}

/**
 * Toggle API key visibility
 */
function toggleKeyVisibility() {
    const keyInput = document.getElementById('api-key');
    if (keyInput.type === 'password') {
        keyInput.type = 'text';
    } else {
        keyInput.type = 'password';
    }
}

/**
 * Open TextReader dashboard
 */
async function openDashboard(e) {
    e.preventDefault();
    const apiUrl = document.getElementById('api-url').value.trim();
    if (apiUrl) {
        chrome.tabs.create({ url: apiUrl });
    }
}

/**
 * Show save status
 */
function showStatus(type, message) {
    const status = document.getElementById('save-status');
    status.textContent = message;
    status.className = `save-status ${type}`;
    status.classList.remove('hidden');
}
