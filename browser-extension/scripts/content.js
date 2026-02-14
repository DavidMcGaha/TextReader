// Content script - Extracts article content from web pages

(function() {
    'use strict';

    /**
     * Extract article content using multiple strategies
     */
    function extractArticleContent() {
        const result = {
            title: '',
            content: '',
            url: window.location.href,
            author: '',
            publishedDate: '',
            excerpt: ''
        };

        // Strategy 1: Try to find article elements
        const article = document.querySelector('article, [role="article"], .article, .post');
        
        // Extract title
        result.title = extractTitle();
        
        // Extract content
        result.content = extractContent(article);
        
        // Extract metadata
        result.author = extractAuthor();
        result.publishedDate = extractPublishDate();
        result.excerpt = extractExcerpt();

        return result;
    }

    /**
     * Extract page title
     */
    function extractTitle() {
        // Try multiple selectors
        const selectors = [
            'h1.article-title',
            'h1.entry-title',
            'h1.post-title',
            '[property="og:title"]',
            '[name="twitter:title"]',
            'article h1',
            'h1',
            'title'
        ];

        for (const selector of selectors) {
            const element = document.querySelector(selector);
            if (element) {
                const content = element.getAttribute('content') || element.textContent;
                if (content && content.trim()) {
                    return content.trim();
                }
            }
        }

        return document.title;
    }

    /**
     * Extract main content
     */
    function extractContent(article) {
        if (article) {
            // Clone to avoid modifying the DOM
            const clone = article.cloneNode(true);
            
            // Remove unwanted elements
            const unwanted = clone.querySelectorAll(
                'script, style, nav, header, footer, aside, ' +
                '.advertisement, .social-share, .comments, ' +
                '[class*="ad-"], [class*="social"], [id*="comment"]'
            );
            unwanted.forEach(el => el.remove());
            
            return clone.textContent.trim();
        }

        // Fallback: get main content
        const main = document.querySelector('main, [role="main"], #content, .content');
        if (main) {
            const clone = main.cloneNode(true);
            const unwanted = clone.querySelectorAll('script, style, nav, header, footer, aside');
            unwanted.forEach(el => el.remove());
            return clone.textContent.trim();
        }

        // Last resort: body text
        return document.body.textContent.trim();
    }

    /**
     * Extract author
     */
    function extractAuthor() {
        const selectors = [
            '[rel="author"]',
            '[property="article:author"]',
            '[name="author"]',
            '.author',
            '.byline'
        ];

        for (const selector of selectors) {
            const element = document.querySelector(selector);
            if (element) {
                const content = element.getAttribute('content') || element.textContent;
                if (content && content.trim()) {
                    return content.trim();
                }
            }
        }

        return '';
    }

    /**
     * Extract publish date
     */
    function extractPublishDate() {
        const selectors = [
            '[property="article:published_time"]',
            '[property="datePublished"]',
            'time[datetime]',
            '.published',
            '.date'
        ];

        for (const selector of selectors) {
            const element = document.querySelector(selector);
            if (element) {
                const datetime = element.getAttribute('datetime') || 
                               element.getAttribute('content') || 
                               element.textContent;
                if (datetime && datetime.trim()) {
                    return datetime.trim();
                }
            }
        }

        return '';
    }

    /**
     * Extract excerpt/description
     */
    function extractExcerpt() {
        const selectors = [
            '[property="og:description"]',
            '[name="description"]',
            '[name="twitter:description"]',
            '.excerpt',
            '.summary'
        ];

        for (const selector of selectors) {
            const element = document.querySelector(selector);
            if (element) {
                const content = element.getAttribute('content') || element.textContent;
                if (content && content.trim()) {
                    return content.trim();
                }
            }
        }

        return '';
    }

    /**
     * Check if page is likely an article
     */
    function isLikelyArticle() {
        // Check for article indicators
        const hasArticleTag = document.querySelector('article, [role="article"]');
        const hasHeading = document.querySelector('h1');
        const hasContent = document.body.textContent.length > 500;
        
        return !!(hasArticleTag || (hasHeading && hasContent));
    }

    // Listen for messages from popup
    chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
        if (request.action === 'extractArticle') {
            try {
                const articleData = extractArticleContent();
                articleData.isLikelyArticle = isLikelyArticle();
                sendResponse({ success: true, data: articleData });
            } catch (error) {
                sendResponse({ success: false, error: error.message });
            }
        }
        return true; // Keep channel open for async response
    });

    // Auto-detect and notify if page is an article
    if (isLikelyArticle()) {
        chrome.runtime.sendMessage({
            action: 'articleDetected',
            url: window.location.href,
            title: extractTitle()
        });
    }
})();
