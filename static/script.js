
const API_BASE_URL = "http://127.0.0.1:8000";
let globalMetrics = {};

document.addEventListener('DOMContentLoaded', () => {
    loadMetrics();
    document.getElementById('factCheckForm').addEventListener('submit', handleFormSubmit);
    
    
    setInterval(loadMetrics, 5000);
});

async function loadMetrics() {
    try {
        const response = await fetch(`${API_BASE_URL}/metrics`);
        if (!response.ok) {
            console.warn('Failed to fetch metrics, status:', response.status);
            return;
        }
        
        const text = await response.text();
        if (!text) {
            console.warn('Empty response from /metrics');
            return;
        }
        
        globalMetrics = JSON.parse(text);
        updateMetricsDisplay();
    } catch (error) {
        console.error('Error loading metrics:', error);
    }
}

function updateMetricsDisplay() {
    document.getElementById('totalPosts').textContent = globalMetrics.total_posts_checked || 0;
    document.getElementById('avgConfidence').textContent = 
        `${Math.round((globalMetrics.average_confidence || 0) * 100)}%`;
    document.getElementById('trueCount').textContent = globalMetrics.true_claims || 0;
    document.getElementById('falseCount').textContent = globalMetrics.false_claims || 0;
    document.getElementById('uncertainCount').textContent = globalMetrics.uncertain_claims || 0;
    document.getElementById('rps').textContent = 
        (globalMetrics.requests_per_second || 0).toFixed(2);
}

async function handleFormSubmit(event) {
    event.preventDefault();
    
    const newsInput = document.getElementById('newsInput').value.trim();
    const useMultiprocessing = document.getElementById('enableMultiprocessing').checked;
    
    if (!newsInput) {
        showError('Please enter news to check');
        return;
    }
    
    
    toggleLoadingSpinner(true);
    
    try {
        
        const posts = newsInput.split('\n')
            .map(post => post.trim())
            .filter(post => post.length > 0);
        
        if (posts.length === 0) {
            showError('Please enter valid news');
            toggleLoadingSpinner(false);
            return;
        }
        
        const requestData = {
            posts: posts,
            use_multiprocessing: useMultiprocessing
        };
        
        console.log('Sending request to /check:', requestData);
        
        
        const response = await fetch(`${API_BASE_URL}/check`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData)
        });
        
        console.log('Response status:', response.status);
        console.log('Response headers:', response.headers);
        
        if (!response.ok) {
            const errorText = await response.text();
            console.error('Error response:', errorText);
            throw new Error(`API returned status ${response.status}: ${errorText}`);
        }
        
        
        let results;
        try {
            results = await response.json();
            console.log('Parsed results:', results);
        } catch (jsonError) {
            const responseText = await response.text();
            console.error('Failed to parse JSON. Response text:', responseText);
            throw new Error(`Invalid JSON response: ${responseText.substring(0, 100)}`);
        }
        
        displayResults(results);
        
        
        setTimeout(loadMetrics, 1000);
        
    } catch (error) {
        showError(`Error: ${error.message}`);
        console.error('Full error:', error);
    } finally {
        toggleLoadingSpinner(false);
    }
}

function displayResults(results) {
    const container = document.getElementById('resultsContainer');
    container.innerHTML = '';
    
    if (results.length === 0) {
        container.innerHTML = '<div class="empty-state"><p>No results found</p></div>';
        return;
    }
    
    results.forEach((result, index) => {
        const resultElement = createResultElement(result, index + 1);
        container.appendChild(resultElement);
    });
}

function createResultElement(result, index) {
    const verdict = result.verdict.toLowerCase();
    const verdictEmoji = {
        'true': '✓',
        'false': '✗',
        'uncertain': '?'
    }[verdict] || '?';
    
    const verdictColor = {
        'true': 'true',
        'false': 'false',
        'uncertain': 'uncertain'
    }[verdict] || 'uncertain';
    
    const confidencePercent = Math.round(result.confidence * 100);
    
    const resultDiv = document.createElement('div');
    resultDiv.className = `result-item ${verdictColor}`;
    
    resultDiv.innerHTML = `
        <div class="result-header">
            <span class="result-verdict ${verdictColor}">
                <span>${verdictEmoji}</span>
                <span>${result.verdict}</span>
            </span>
            <span style="margin-left: auto; color: #6b7280; font-size: 0.85rem;">Result #${index}</span>
        </div>
        
        <div class="result-post">
            📰 <strong>News:</strong> ${escapeHtml(result.post)}
        </div>
        
        <div class="result-claim">
            💭 <strong>Extracted Claim:</strong> ${escapeHtml(result.claim)}
        </div>
        
        <div class="result-details">
            <div class="detail-item">
                <span class="detail-label">Confidence</span>
                <div style="width: 60%;">
                    <div class="detail-value">${confidencePercent}%</div>
                    <div class="confidence-bar">
                        <div class="confidence-fill" style="width: ${confidencePercent}%;"></div>
                    </div>
                </div>
            </div>
            
            <div class="detail-item">
                <span class="detail-label">Similarity Score</span>
                <span class="detail-value">${(result.similarity_score * 100).toFixed(1)}%</span>
            </div>
            
            <div class="detail-item">
                <span class="detail-label">Processing Time</span>
                <span class="detail-value">${result.processing_time_ms.toFixed(2)}ms</span>
            </div>
            
            <div class="detail-item">
                <span class="detail-label">Temporal Context</span>
                <span class="detail-value">${capitalizeFirst(result.temporal_context)}</span>
            </div>
            
            <div class="detail-item">
                <span class="detail-label">Language Detection</span>
                <span class="detail-value">${result.similarity_method}</span>
            </div>
            
            <div class="detail-item">
                <span class="detail-label">Has Negation</span>
                <span class="detail-value">${result.has_negation ? 'Yes' : 'No'}</span>
            </div>
        </div>
        
        <div class="matched-fact">
            <div class="matched-fact-label">📚 Matched Fact Database Entry:</div>
            <div>${escapeHtml(result.matched_fact)}</div>
        </div>
        
        ${result.matched_keywords && result.matched_keywords.length > 0 ? `
            <div style="margin-top: 1rem; display: flex; flex-wrap: wrap; gap: 0.5rem;">
                <span style="color: #6b7280; font-size: 0.85rem; width: 100%; text-transform: uppercase;">Matched Keywords:</span>
                ${result.matched_keywords.map(kw => `
                    <span style="
                        background: rgba(99, 102, 241, 0.1);
                        color: var(--primary-color);
                        padding: 0.25rem 0.75rem;
                        border-radius: 999px;
                        font-size: 0.8rem;
                        font-weight: 500;
                    ">#${escapeHtml(kw)}</span>
                `).join('')}
            </div>
        ` : ''}
    `;
    
    return resultDiv;
}

function toggleLoadingSpinner(show) {
    document.getElementById('loadingSpinner').style.display = show ? 'block' : 'none';
    document.getElementById('newsInput').disabled = show;
    document.querySelector('button[type="submit"]').disabled = show;
}

function showError(message) {
    const container = document.getElementById('resultsContainer');
    container.innerHTML = `
        <div style="
            background: rgba(239, 68, 68, 0.1);
            border-left: 4px solid var(--danger-color);
            padding: 1.5rem;
            border-radius: 8px;
            color: var(--danger-color);
            animation: slideIn 0.3s ease;
        ">
            <strong>❌ Error</strong><br>
            ${escapeHtml(message)}
        </div>
    `;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function capitalizeFirst(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

function showAPIInfo() {
    document.getElementById('apiModal').style.display = 'flex';
}

function closeAPIInfo() {
    document.getElementById('apiModal').style.display = 'none';
}

document.addEventListener('keydown', (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        document.getElementById('factCheckForm').dispatchEvent(new Event('submit'));
    }
});
