// Background service worker - Handles API communication

const DEFAULT_SETTINGS = {
    apiUrl: 'http://localhost:5000',
    apiKey: '',
    defaultEngine: 'gtts',
    autoDetect: true
};

// Initialize extension
chrome.runtime.onInstalled.addListener(() => {
    console.log('TextReader extension installed');
    
    // Set default settings
    chrome.storage.sync.get(['settings'], (result) => {
        if (!result.settings) {
            chrome.storage.sync.set({ settings: DEFAULT_SETTINGS });
        }
    });
});

// Listen for messages from content script or popup
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'convertArticle') {
        handleConvertArticle(request.data, sendResponse);
        return true; // Keep channel open for async response
    }
    
    if (request.action === 'checkConnection') {
        checkConnection(sendResponse);
        return true;
    }
    
    if (request.action === 'articleDetected') {
        handleArticleDetection(request);
    }
});

/**
 * Convert article via TextReader API
 */
async function handleConvertArticle(articleData, sendResponse) {
    try {
        // Get settings
        const result = await chrome.storage.sync.get(['settings']);
        const settings = result.settings || DEFAULT_SETTINGS;
        
        const apiUrl = settings.apiUrl || DEFAULT_SETTINGS.apiUrl;
        const apiKey = settings.apiKey || '';
        
        // Prepare API request
        const headers = {
            'Content-Type': 'application/json'
        };
        
        if (apiKey) {
            headers['Authorization'] = `Bearer ${apiKey}`;
        }
        
        const payload = {
            type: 'url',
            source: articleData.url,
            title: articleData.title,
            engine: articleData.engine || settings.defaultEngine,
            metadata: {
                author: articleData.author,
                published_date: articleData.publishedDate,
                excerpt: articleData.excerpt
            }
        };
        
        // Make API request
        const response = await fetch(`${apiUrl}/api/webhook/convert`, {
            method: 'POST',
            headers: headers,
            body: JSON.stringify(payload)
        });
        
        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.detail || `API error: ${response.status}`);
        }
        
        const data = await response.json();
        
        sendResponse({
            success: true,
            jobId: data.job_id,
            message: 'Article queued for conversion',
            apiUrl: apiUrl
        });
        
        // Show notification
        chrome.notifications.create({
            type: 'basic',
            iconUrl: 'icons/icon48.png',
            title: 'TextReader',
            message: `Article "${articleData.title}" queued for conversion`
        });
        
    } catch (error) {
        console.error('Error converting article:', error);
        sendResponse({
            success: false,
            error: error.message
        });
    }
}

/**
 * Check connection to TextReader API
 */
async function checkConnection(sendResponse) {
    try {
        const result = await chrome.storage.sync.get(['settings']);
        const settings = result.settings || DEFAULT_SETTINGS;
        const apiUrl = settings.apiUrl || DEFAULT_SETTINGS.apiUrl;
        
        const response = await fetch(`${apiUrl}/api/health`, {
            method: 'GET',
            headers: { 'Content-Type': 'application/json' }
        });
        
        if (response.ok) {
            sendResponse({ connected: true });
        } else {
            sendResponse({ connected: false, error: `HTTP ${response.status}` });
        }
    } catch (error) {
        sendResponse({ connected: false, error: error.message });
    }
}

/**
 * Handle article detection from content script
 */
function handleArticleDetection(request) {
    // Could show badge or notification
    chrome.action.setBadgeText({ text: '📄' });
    chrome.action.setBadgeBackgroundColor({ color: '#667eea' });
}

/**
 * Handle toolbar icon click
 */
chrome.action.onClicked.addListener((tab) => {
    // Extension will open popup automatically
});
