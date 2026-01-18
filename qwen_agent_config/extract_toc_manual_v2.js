/**
 * HiCAD Help Site - Manual TOC Extractor V2
 * Enhanced version that handles frames and dynamic menus
 */

(function() {
    console.log('Extracting HiCAD Help TOC (Enhanced)...');

    const toc = {
        extraction_date: new Date().toISOString().split('T')[0],
        base_url: 'https://help.isdgroup.com/help/1033/2025/hicad/',
        pages: [],
        priority_5_urls: [],
        priority_4_urls: [],
        priority_3_urls: [],
        categories: {}
    };

    function categorizeLink(text, href) {
        const textLower = text.toLowerCase();
        const hrefLower = href.toLowerCase();
        let category = 'General';
        let priority = 1;

        if (textLower.includes('com') || textLower.includes('automation') || hrefLower.includes('/com/')) {
            if (textLower.includes('func')) {
                category = 'COM_FUNC';
                priority = 5;
            } else if (textLower.includes('interface') || textLower.includes('class')) {
                category = 'COM_Interface';
                priority = 5;
            } else if (textLower.includes('object')) {
                category = 'COM_Object';
                priority = 5;
            } else {
                category = 'COM_General';
                priority = 4;
            }
        } else if (hrefLower.includes('/api/') || textLower.includes('api')) {
            category = 'API_Reference';
            priority = 4;
        } else if (textLower.includes('geometry') || textLower.includes('element')) {
            category = 'API_Geometry';
            priority = 4;
        } else if (textLower.includes('beam') || textLower.includes('column') || textLower.includes('profile')) {
            category = 'API_Geometry';
            priority = 5;
        } else if (textLower.includes('action') || textLower.includes('command')) {
            category = 'API_Action';
            priority = 4;
        } else if (textLower.includes('example') || textLower.includes('sample')) {
            category = 'Example';
            priority = 3;
        } else if (textLower.includes('vbscript') || textLower.includes('macro') || textLower.includes('script')) {
            category = 'Scripting';
            priority = 4;
        }

        return { category, priority };
    }

    function extractLinksFromElement(element) {
        const links = element.querySelectorAll('a[href]');
        const seen = new Set();
        let count = 0;

        links.forEach(link => {
            const href = link.href;
            const text = link.textContent.trim();

            if (!text || !href || href.startsWith('javascript:') || seen.has(href)) {
                return;
            }

            if (!href.includes('help.isdgroup.com') && !href.includes('.htm')) {
                return;
            }

            seen.add(href);

            const { category, priority } = categorizeLink(text, href);

            const pageInfo = {
                title: text,
                url: href,
                category: category,
                priority: priority
            };

            toc.pages.push(pageInfo);

            if (priority === 5) {
                toc.priority_5_urls.push(href);
            } else if (priority === 4) {
                toc.priority_4_urls.push(href);
            } else if (priority === 3) {
                toc.priority_3_urls.push(href);
            }

            toc.categories[category] = (toc.categories[category] || 0) + 1;
            count++;
        });

        return count;
    }

    // Try to find TOC in different locations
    console.log('Searching for TOC in main document...');
    let mainCount = extractLinksFromElement(document);
    console.log(`Found ${mainCount} links in main document`);

    // Check if there are frames
    const frames = window.frames;
    if (frames.length > 0) {
        console.log(`Found ${frames.length} frame(s), searching each...`);

        for (let i = 0; i < frames.length; i++) {
            try {
                const frame = frames[i];
                const frameDoc = frame.document;
                console.log(`Checking frame ${i}...`);

                let frameCount = extractLinksFromElement(frameDoc);
                console.log(`Found ${frameCount} links in frame ${i}`);
            } catch (e) {
                console.log(`Cannot access frame ${i} (cross-origin): ${e.message}`);
            }
        }
    }

    // Look for TOC in specific containers
    const tocSelectors = [
        '[role="tree"]',
        '[role="navigation"]',
        '.tree-container',
        '.toc',
        '#toc',
        '.navigation',
        '.sidebar',
        '[data-role="toc"]'
    ];

    for (const selector of tocSelectors) {
        const container = document.querySelector(selector);
        if (container) {
            console.log(`Found TOC container: ${selector}`);
            let containerCount = extractLinksFromElement(container);
            console.log(`Extracted ${containerCount} additional links`);
        }
    }

    // Remove duplicates from pages
    const uniquePages = [];
    const seenUrls = new Set();

    toc.pages.forEach(page => {
        if (!seenUrls.has(page.url)) {
            seenUrls.add(page.url);
            uniquePages.push(page);
        }
    });

    toc.pages = uniquePages;
    toc.total_pages = toc.pages.length;

    // Deduplicate priority URLs
    toc.priority_5_urls = [...new Set(toc.priority_5_urls)];
    toc.priority_4_urls = [...new Set(toc.priority_4_urls)];
    toc.priority_3_urls = [...new Set(toc.priority_3_urls)];

    console.log(`\n=== Extraction Complete ===`);
    console.log(`Total unique pages found: ${toc.total_pages}`);
    console.log(`Priority 5 (Critical): ${toc.priority_5_urls.length}`);
    console.log(`Priority 4 (High): ${toc.priority_4_urls.length}`);
    console.log(`Priority 3 (Medium): ${toc.priority_3_urls.length}`);
    console.log(`\nCategories:`);
    Object.entries(toc.categories).sort((a, b) => b[1] - a[1]).forEach(([cat, count]) => {
        console.log(`  ${cat}: ${count}`);
    });
    console.log(`\n=== COPY THE JSON BELOW ===\n`);
    console.log(JSON.stringify(toc, null, 2));
    console.log(`\n=== END JSON ===`);

    // Also make it easy to copy
    console.log('\nTIP: Right-click the object below and select "Copy Object"');
    console.log(toc);

    return toc;
})();
