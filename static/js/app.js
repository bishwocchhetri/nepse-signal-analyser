let chart = null;

// Load tickers on page load
document.addEventListener('DOMContentLoaded', function() {
    loadTickers();
    
    // Enter key support
    document.getElementById('tickerInput').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            e.preventDefault();
            getSignal(e);
        }
    });
});

// Load available tickers
function loadTickers() {
    fetch('/tickers')
        .then(response => response.json())
        .then(data => {
            const container = document.getElementById('tickerTags');
            container.innerHTML = '';
            
            // Update count
            document.getElementById('tickerCount').textContent = data.count || 0;
            
            if (data.tickers && data.tickers.length > 0) {
                // Show first 20 tickers
                const displayTickers = data.tickers.slice(0, 20);
                displayTickers.forEach(ticker => {
                    const tag = document.createElement('a');
                    tag.href = '#';
                    tag.className = 'ticker-tag';
                    tag.textContent = ticker;
                    tag.onclick = function(e) {
                        e.preventDefault();
                        document.getElementById('tickerInput').value = ticker;
                        getSignal(e);
                    };
                    container.appendChild(tag);
                });
                
                if (data.tickers.length > 20) {
                    const more = document.createElement('span');
                    more.className = 'ticker-tag';
                    more.textContent = `+${data.tickers.length - 20} more`;
                    more.style.cursor = 'default';
                    container.appendChild(more);
                }
            } else {
                container.innerHTML = `
                    <span class="text-muted">
                        <i class="fas fa-exclamation-circle me-2"></i>
                        No tickers found. Please add CSV files to the data/ directory.
                    </span>
                `;
            }
        })
        .catch(error => {
            console.error('Error loading tickers:', error);
            document.getElementById('tickerTags').innerHTML = `
                <span class="text-danger">
                    <i class="fas fa-exclamation-circle me-2"></i>
                    Error loading tickers: ${error.message}
                </span>
            `;
        });
}

// Get signal for a ticker
function getSignal(event) {
    event.preventDefault();
    
    const ticker = document.getElementById('tickerInput').value.trim().toUpperCase();
    if (!ticker) {
        showToast('Please enter a ticker symbol', 'warning');
        return;
    }
    
    // Show loading
    document.getElementById('loadingSpinner').classList.add('show');
    document.getElementById('signalResult').classList.remove('show');
    
    // Fetch signal
    fetch(`/signal/${ticker}`)
        .then(response => {
            if (!response.ok) {
                return response.json().then(err => {
                    throw new Error(err.detail || 'Failed to get signal');
                });
            }
            return response.json();
        })
        .then(data => {
            document.getElementById('loadingSpinner').classList.remove('show');
            displaySignal(data, ticker);  // Pass ticker to displaySignal
        })
        .catch(error => {
            document.getElementById('loadingSpinner').classList.remove('show');
            showToast(error.message || 'Error fetching signal', 'danger');
            console.error('Error:', error);
        });
}

// Display signal data
function displaySignal(data, ticker) {  // Added ticker parameter
    // Show result card
    const result = document.getElementById('signalResult');
    result.classList.add('show');
    
    // Ticker info
    document.getElementById('signalTicker').textContent = data.ticker || ticker || '-';
    document.getElementById('signalDate').textContent = data.date ? `📅 ${data.date}` : '-';
    
    // Signal badge
    const badge = document.getElementById('signalBadge');
    const signal = data.signal || 'HOLD';
    badge.textContent = signal;
    badge.className = 'signal-badge';
    
    if (signal.includes('STRONG BUY') || signal === 'BUY') {
        badge.classList.add(signal === 'STRONG BUY' ? 'buy-strong' : 'buy');
    } else if (signal.includes('STRONG SELL') || signal === 'SELL') {
        badge.classList.add(signal === 'STRONG SELL' ? 'sell-strong' : 'sell');
    } else {
        badge.classList.add('hold');
    }
    
    // Metrics
    document.getElementById('metricClose').textContent = data.close ? `Rs. ${data.close.toFixed(2)}` : '-';
    document.getElementById('metricRSI').textContent = data.rsi ? data.rsi.toFixed(2) : '-';
    document.getElementById('metricSMA20').textContent = data.sma_20 ? data.sma_20.toFixed(2) : '-';
    document.getElementById('metricSMA50').textContent = data.sma_50 ? data.sma_50.toFixed(2) : '-';
    document.getElementById('metricDataPoints').textContent = data.data_points || '-';
    
    // Reasoning
    document.getElementById('signalReasoning').innerHTML = `
        <i class="fas fa-lightbulb me-2" style="color: var(--primary);"></i>
        ${data.reasoning || 'No reasoning available'}
    `;
    
    // Load chart using the ticker passed to this function
    loadChart(ticker);
    
    // Scroll to result
    result.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Load price chart
function loadChart(ticker) {
    if (!ticker) {
        console.error('No ticker provided for chart');
        return;
    }
    
    fetch(`/history/${ticker}?limit=100`)
        .then(response => {
            if (!response.ok) {
                throw new Error('Failed to load history');
            }
            return response.json();
        })
        .then(data => {
            if (!data.history || data.history.length === 0) {
                return;
            }
            
            const ctx = document.getElementById('priceChart').getContext('2d');
            
            // Destroy existing chart
            if (chart) {
                chart.destroy();
            }
            
            // Prepare data
            const labels = data.history.map(d => d.date);
            const closeData = data.history.map(d => d.close);
            const sma20Data = data.history.map(d => d.sma_20);
            const sma50Data = data.history.map(d => d.sma_50);
            
            chart = new Chart(ctx, {
                type: 'line',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'Close Price',
                            data: closeData,
                            borderColor: '#6C3CE1',
                            backgroundColor: 'rgba(108, 60, 225, 0.1)',
                            borderWidth: 2,
                            fill: true,
                            tension: 0.4,
                            pointRadius: 0
                        },
                        {
                            label: 'SMA 20',
                            data: sma20Data,
                            borderColor: '#00D4AA',
                            borderWidth: 2,
                            fill: false,
                            tension: 0.4,
                            pointRadius: 0,
                            borderDash: [5, 5]
                        },
                        {
                            label: 'SMA 50',
                            data: sma50Data,
                            borderColor: '#FF6B6B',
                            borderWidth: 2,
                            fill: false,
                            tension: 0.4,
                            pointRadius: 0,
                            borderDash: [5, 5]
                        }
                    ]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: {
                            labels: {
                                color: '#8A8AA0',
                                font: { size: 11 }
                            }
                        }
                    },
                    scales: {
                        x: {
                            ticks: {
                                color: '#8A8AA0',
                                font: { size: 10 },
                                maxTicksLimit: 20
                            },
                            grid: {
                                color: 'rgba(255,255,255,0.05)'
                            }
                        },
                        y: {
                            ticks: {
                                color: '#8A8AA0',
                                font: { size: 10 }
                            },
                            grid: {
                                color: 'rgba(255,255,255,0.05)'
                            }
                        }
                    }
                }
            });
        })
        .catch(error => {
            console.error('Error loading chart:', error);
        });
}

// Toast notification
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = 'toast-custom mb-2';
    
    const colors = {
        success: '#00D4AA',
        danger: '#FF6B6B',
        warning: '#FFC107',
        info: '#6C3CE1'
    };
    
    toast.innerHTML = `
        <div class="d-flex justify-content-between align-items-center">
            <div>
                <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'danger' ? 'exclamation-circle' : type === 'warning' ? 'exclamation-triangle' : 'info-circle'}" 
                   style="color: ${colors[type] || colors.info}; margin-right: 10px;"></i>
                ${message}
            </div>
            <button class="toast-close" onclick="this.parentElement.parentElement.remove()">
                <i class="fas fa-times"></i>
            </button>
        </div>
    `;
    
    container.appendChild(toast);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        if (toast.parentElement) {
            toast.remove();
        }
    }, 5000);
}