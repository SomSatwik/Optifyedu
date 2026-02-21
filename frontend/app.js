// Configuration
const getApiUrl = () => document.getElementById('api-url').value;
const getApiKey = () => document.getElementById('api-key').value;

// Tab Management
function showTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    document.querySelectorAll('.tab').forEach(tab => {
        tab.classList.remove('active');
    });

    // Show selected tab
    document.getElementById(`${tabName}-tab`).classList.add('active');
    event.target.classList.add('active');
}

// Upload Form Handler
document.getElementById('upload-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const resultDiv = document.getElementById('upload-result');
    const submitBtn = e.target.querySelector('button[type="submit"]');

    try {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="loading"></span> Processing...';
        resultDiv.innerHTML = '';

        const formData = new FormData();
        formData.append('file', document.getElementById('pdf-file').files[0]);
        formData.append('subject_name', document.getElementById('subject-name').value);
        formData.append('course_id', document.getElementById('course-id').value);
        formData.append('institution_id', document.getElementById('institution-id').value);
        formData.append('check_contradictions', document.getElementById('check-contradictions').checked);

        const response = await fetch(`${getApiUrl()}/api/v1/upload/`, {
            method: 'POST',
            headers: {
                'X-API-Key': getApiKey()
            },
            body: formData
        });

        const data = await response.json();

        if (response.ok && data.success) {
            let html = `
                <div class="success">
                    <h3>✅ Upload Successful!</h3>
                    <p><strong>Chunks Created:</strong> ${data.chunk_count}</p>
                    <p><strong>Collection ID:</strong> ${data.collection_id}</p>
            `;

            if (data.contradictions && data.contradictions.length > 0) {
                html += `
                    <div style="margin-top: 1rem; padding: 1rem; background: #fef3c7; border-radius: 6px;">
                        <strong>⚠️ Contradictions Found:</strong>
                        <ul style="margin-top: 0.5rem;">
                            ${data.contradictions.map(c => `<li>${c}</li>`).join('')}
                        </ul>
                    </div>
                `;
            }

            html += '</div>';
            resultDiv.innerHTML = html;
        } else {
            throw new Error(data.detail || 'Upload failed');
        }
    } catch (error) {
        resultDiv.innerHTML = `
            <div class="error">
                <h3>❌ Upload Failed</h3>
                <p>${error.message}</p>
            </div>
        `;
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Upload & Process';
    }
});

// Query Form Handler
document.getElementById('query-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const resultDiv = document.getElementById('query-result');
    const submitBtn = e.target.querySelector('button[type="submit"]');

    try {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="loading"></span> Thinking...';
        resultDiv.innerHTML = '';

        const payload = {
            question: document.getElementById('question').value,
            course_id: document.getElementById('query-course-id').value,
            mode: document.getElementById('answer-mode').value
        };

        const response = await fetch(`${getApiUrl()}/api/v1/query/ask`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-API-Key': getApiKey()
            },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (response.ok) {
            if (data.refused) {
                resultDiv.innerHTML = `
                    <div class="error">
                        <h3>🚫 Query Refused</h3>
                        <p>${data.refusal_reason || 'Confidence too low to provide a reliable answer.'}</p>
                    </div>
                `;
            } else {
                const confidenceClass = `confidence-${data.confidence.level}`;
                const riskClass = `risk-${data.confidence.risk_tag.toLowerCase().replace('_', '-')}`;

                resultDiv.innerHTML = `
                    <div class="answer-card">
                        <div>
                            <span class="confidence-badge ${confidenceClass}">
                                ${data.confidence.level.toUpperCase()} CONFIDENCE
                            </span>
                            <span class="risk-tag ${riskClass}">
                                ${data.confidence.risk_tag.replace('_', ' ')}
                            </span>
                        </div>
                        <h3 style="margin: 1rem 0 0.5rem 0;">Answer:</h3>
                        <p style="line-height: 1.8;">${data.answer}</p>
                        <div style="margin-top: 1rem; padding-top: 1rem; border-top: 1px solid #e5e7eb; font-size: 0.875rem; color: #6b7280;">
                            <strong>Similarity Score:</strong> ${(data.confidence.average_similarity * 100).toFixed(1)}% | 
                            <strong>Processing Time:</strong> ${data.processing_time_ms.toFixed(0)}ms |
                            <strong>Sources:</strong> ${data.sources.length} chunks
                        </div>
                    </div>
                `;
            }
        } else {
            throw new Error(data.detail || 'Query failed');
        }
    } catch (error) {
        resultDiv.innerHTML = `
            <div class="error">
                <h3>❌ Query Failed</h3>
                <p>${error.message}</p>
            </div>
        `;
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Ask Question';
    }
});

// Analytics Form Handler
document.getElementById('analytics-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const resultDiv = document.getElementById('analytics-result');
    const submitBtn = e.target.querySelector('button[type="submit"]');

    try {
        submitBtn.disabled = true;
        submitBtn.innerHTML = '<span class="loading"></span> Loading...';
        resultDiv.innerHTML = '';

        const courseId = document.getElementById('analytics-course-id').value;

        const response = await fetch(`${getApiUrl()}/api/v1/analytics/${courseId}`, {
            headers: {
                'X-API-Key': getApiKey()
            }
        });

        const data = await response.json();

        if (response.ok) {
            const riskDist = data.risk_distribution || {};

            let html = `
                <div class="success">
                    <h3>📊 Analytics for ${data.course_id}</h3>
                    <div class="analytics-grid">
                        <div class="stat-card">
                            <div class="stat-value">${data.total_questions}</div>
                            <div class="stat-label">Total Questions</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${(data.average_confidence * 100).toFixed(0)}%</div>
                            <div class="stat-label">Avg Confidence</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${riskDist.SOURCE_BACKED || 0}</div>
                            <div class="stat-label">Source Backed</div>
                        </div>
                        <div class="stat-card">
                            <div class="stat-value">${riskDist.PARTIALLY_INFERRED || 0}</div>
                            <div class="stat-label">Partially Inferred</div>
                        </div>
                    </div>
            `;

            if (data.learning_gaps && data.learning_gaps.length > 0) {
                html += `
                    <div style="margin-top: 1.5rem;">
                        <h4>🎯 Learning Gaps (Low Confidence Queries):</h4>
                        <ul style="margin-top: 0.5rem;">
                            ${data.learning_gaps.slice(0, 5).map(gap => `<li>${gap}</li>`).join('')}
                        </ul>
                    </div>
                `;
            }

            html += `
                <p style="margin-top: 1rem; font-size: 0.875rem; color: #6b7280;">
                    Last updated: ${new Date(data.last_updated).toLocaleString()}
                </p>
                </div>
            `;

            resultDiv.innerHTML = html;
        } else {
            throw new Error(data.detail || 'Failed to load analytics');
        }
    } catch (error) {
        resultDiv.innerHTML = `
            <div class="error">
                <h3>❌ Analytics Load Failed</h3>
                <p>${error.message}</p>
            </div>
        `;
    } finally {
        submitBtn.disabled = false;
        submitBtn.textContent = 'Load Analytics';
    }
});
