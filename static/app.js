document.getElementById('analyzeForm').addEventListener('submit', async (e) => {
    e.preventDefault();

    const ticker = document.getElementById('ticker').value;
    const timestamp = document.getElementById('timestamp').value;
    const interval = document.getElementById('interval').value;
    const beforeRange = document.getElementById('beforeRange').value;
    const afterRange = document.getElementById('afterRange').value;

    // UI Loading State
    const btnText = document.getElementById('btnText');
    const loader = document.getElementById('loader');
    const submitBtn = e.target.querySelector('button');
    const resultsSection = document.getElementById('resultsSection');

    btnText.style.display = 'none';
    loader.style.display = 'block';
    submitBtn.disabled = true;
    resultsSection.classList.add('hidden');

    try {
        const response = await fetch('/api/data', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                ticker: ticker,
                timestamp: timestamp, // Sends ISO string: "2026-01-13T20:44:00"
                interval: interval,
                before_minutes: parseInt(beforeRange, 10),
                after_minutes: parseInt(afterRange, 10)
            })
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Failed to fetch data');
        }

        const data = await response.json();
        renderResults(data);

    } catch (error) {
        alert("Error: " + error.message);
    } finally {
        btnText.style.display = 'block';
        loader.style.display = 'none';
        submitBtn.disabled = false;
    }
});

// Helper to format in NY time
function formatNYTime(isoString, includeDate = true) {
    const d = new Date(isoString);
    return d.toLocaleString('en-US', {
        timeZone: 'America/New_York',
        // default to locale format, but force NY
    });
}
function formatNYTimeOnly(isoString) {
    const d = new Date(isoString);
    return d.toLocaleTimeString('en-US', {
        timeZone: 'America/New_York',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function renderResults(response) {
    const meta = response.meta;
    const results = response.data;

    // Update Header
    document.getElementById('rangeStart').textContent = meta.start_time_display;
    document.getElementById('rangeTarget').textContent = meta.target_time_display;
    document.getElementById('rangeEnd').textContent = meta.end_time_display;

    const tbody = document.querySelector('#dataTable tbody');
    tbody.innerHTML = '';

    if (results.length === 0) {
        tbody.innerHTML = '<tr><td colspan="4" style="text-align: center;">No data found for this range.</td></tr>';
    } else {
        results.forEach(row => {
            const tr = document.createElement('tr');

            tr.innerHTML = `
                <td>${row.market_time}</td> <!-- Use backend formatted string -->
                <td style="color: #10b981; font-family: monospace; font-size: 1.1em;">$${row.price.toFixed(2)}</td>
                <td style="font-family: monospace;">${row.volume.toLocaleString()}</td>
                <td style="font-family: monospace; color: #a0a8b8;" title="Calculation: (${(row.volume_history || []).reduce((a, b) => a + b, 0).toLocaleString()}) / ${(row.volume_history || []).length} days">
                    ${Math.round(row.average_volume).toLocaleString()}
                </td>
                <td style="font-family: monospace; color: #a0a8b8;" title="Calculation: Avg of last 14 candles">
                    ${(row.average_atr || 0).toFixed(2)}
                </td>
                <td style="font-family: monospace; color: #a0a8b8;">
                    ${(row.accumulated_volume || 0).toLocaleString()}
                </td>
                <td style="font-family: monospace; color: #64748b; font-size: 0.9em; max-width: 200px; overflow-x: auto;">${(row.volume_history || []).join(', ')}</td>
            `;
            tbody.appendChild(tr);
        });
    }

    document.getElementById('resultsSection').classList.remove('hidden');

    renderChart(results, meta);
}

let myChart = null;

function renderChart(data, meta) {
    const ctx = document.getElementById('stockChart').getContext('2d');

    // Prepare data
    const labels = data.map(item => {
        return item.market_time; // Use backend formatted string
    });

    const prices = data.map(item => item.price);
    const volumes = data.map(item => item.volume);

    if (myChart) {
        myChart.destroy();
    }

    myChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Price',
                    data: prices,
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    borderWidth: 2,
                    tension: 0.1,
                    yAxisID: 'y',
                    pointRadius: 0,
                    pointHoverRadius: 4
                },
                {
                    label: 'Volume',
                    data: volumes,
                    type: 'bar',
                    backgroundColor: 'rgba(59, 130, 246, 0.3)',
                    borderColor: 'rgba(59, 130, 246, 0.8)',
                    borderWidth: 1,
                    yAxisID: 'y1'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: {
                    labels: {
                        color: '#a0a8b8'
                    }
                },
                tooltip: {
                    theme: 'dark'
                }
            },
            scales: {
                x: {
                    ticks: {
                        color: '#a0a8b8',
                        maxTicksLimit: 10
                    },
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    }
                },
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    grid: {
                        color: 'rgba(255, 255, 255, 0.05)'
                    },
                    ticks: {
                        color: '#10b981'
                    },
                    title: {
                        display: true,
                        text: 'Price ($)',
                        color: '#10b981'
                    }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    grid: {
                        drawOnChartArea: false,
                    },
                    ticks: {
                        color: '#3b82f6'
                    },
                    title: {
                        display: true,
                        text: 'Volume',
                        color: '#3b82f6'
                    }
                }
            }
        }
    });
}
