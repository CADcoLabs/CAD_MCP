/**
 * HiCAD Help Site - Manual TOC Extractor
 *
 * INSTRUCTIONS:
 * 1. Open https://help.isdgroup.com/help/1033/2025/hicad/hicad.html?skinName=ISD_HTML5&skinname=ISD_HTML5 in your browser
 * 2. Open Developer Tools (F12)
 * 3. Go to Console tab
 * 4. Paste this entire script and press Enter
 * 5. Copy the JSON output
 * 6. Save it to: docs/hicad_help_toc.json
 */

(function() {
    console.log('Extracting HiCAD Help TOC...');

    const toc = {
        extraction_date: new Date().toISOString().split('T')[0],
        base_url: 'https://help.isdgroup.com/help/1033/2025/hicad/hicad.html',
        pages: [],
        priority_5_urls: [],
        priority_4_urls: [],
        priority_3_urls: [],
        categories: {}
    };

    // Function to categorize and prioritize links
    function categorizeLink(text, href) {
        const textLower = text.toLowerCase();
        const hrefLower = href.toLowerCase();

        let category = 'General';
        let priority = 1;

        // High-priority API/COM categories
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
        }

        return { category, priority };
    }

    // Extract all links from the page
    const links = document.querySelectorAll('a[href]');
    const seen = new Set();

    links.forEach(link => {
        const href = link.href;
        const text = link.textContent.trim();

        // Skip duplicates, empty links, and javascript links
        if (!text || !href || href.startsWith('javascript:') || seen.has(href)) {
            return;
        }

        // Only include links from the help domain
        if (!href.includes('help.isdgroup.com')) {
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

        // Add to priority lists
        if (priority === 5) {
            toc.priority_5_urls.push(href);
        } else if (priority === 4) {
            toc.priority_4_urls.push(href);
        } else if (priority === 3) {
            toc.priority_3_urls.push(href);
        }

        // Count categories
        toc.categories[category] = (toc.categories[category] || 0) + 1;
    });

    toc.total_pages = toc.pages.length;

    console.log(`\n=== Extraction Complete ===`);
    console.log(`Total pages found: ${toc.total_pages}`);
    console.log(`Priority 5 (Critical): ${toc.priority_5_urls.length}`);
    console.log(`Priority 4 (High): ${toc.priority_4_urls.length}`);
    console.log(`Priority 3 (Medium): ${toc.priority_3_urls.length}`);
    console.log(`\nCategories:`);
    Object.entries(toc.categories).sort((a, b) => b[1] - a[1]).forEach(([cat, count]) => {
        console.log(`  ${cat}: ${count}`);
    });
    console.log(`\n=== COPY THE JSON BELOW ===\n`);
    console.log(JSON.stringify(toc, null, 2));
    console.log(`\n=== Save this to: docs/hicad_help_toc.json ===`);

    return toc;
})();
