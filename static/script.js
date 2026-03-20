document.addEventListener('DOMContentLoaded', function () {
    loadOverview();
    loadCities();

    // Check system preference for theme
    if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
        document.body.setAttribute('data-theme', 'dark');
        document.getElementById('theme-switch').checked = true;
    }
});

// Theme Toggle
window.toggleTheme = function () {
    const isDark = document.getElementById('theme-switch').checked;
    document.body.setAttribute('data-theme', isDark ? 'dark' : 'light');

    // Refresh charts to update text color
    Chart.helpers.each(Chart.instances, function (instance) {
        instance.options.scales.x.ticks.color = isDark ? '#9ca3af' : '#6b7280';
        instance.options.scales.y.ticks.color = isDark ? '#9ca3af' : '#6b7280';
        instance.options.plugins.legend.labels.color = isDark ? '#f9fafb' : '#1f2937';
        instance.update();
    });
};

// Tab Switching
window.openTab = function (evt, tabName) {
    const tabContents = document.getElementsByClassName("tab-content");
    for (let i = 0; i < tabContents.length; i++) {
        tabContents[i].classList.remove("active");
    }

    const tabLinks = document.getElementsByClassName("tab-link");
    for (let i = 0; i < tabLinks.length; i++) {
        tabLinks[i].classList.remove("active");
    }

    document.getElementById(tabName).classList.add("active");
    evt.currentTarget.classList.add("active");

    if (tabName === 'map') loadMap();
    if (tabName === 'stats') loadStats();
    if (tabName === 'clustering') loadClustering();
    if (tabName === 'anomalies') loadAnomalies();
};

// Overview
async function loadOverview() {
    try {
        const res = await fetch('/api/overview');
        const data = await res.json();

        // KPIs
        document.querySelector('#kpi-cities .kpi-value').textContent = data.total_cities;
        document.querySelector('#kpi-states .kpi-value').textContent = data.total_states;
        document.querySelector('#kpi-pm25 .kpi-value').textContent = data.pm25_avg;
        document.querySelector('#kpi-pm10 .kpi-value').textContent = data.pm10_avg;

        if (data.most_polluted) {
            document.querySelector('#kpi-polluted .kpi-value').textContent = data.most_polluted.city;
            document.querySelector('#kpi-polluted .small-text')?.classList.add('small-text');
        }

        document.querySelector('#kpi-high-pollution .kpi-value').textContent = data.high_pollution_pct + '%';
        document.querySelector('#kpi-anomalies .kpi-value').textContent = data.anomalous_cities;
        document.querySelector('#kpi-anomaly-rate .kpi-value').textContent = data.anomaly_rate + '%';

        // Health Advisory
        document.getElementById('health-text').textContent = data.health_advisory;

        // Populate Top 5 Table
        const tbody = document.querySelector('#top5-table tbody');
        tbody.innerHTML = '';
        data.top_5_cities.forEach((city, idx) => {
            const row = `<tr><td>${idx + 1}</td><td>${city.city}</td><td>${city.aqi}</td></tr>`;
            tbody.innerHTML += row;
        });

        // Render Overview Charts
        renderOverviewCharts(data);

    } catch (e) {
        console.error("Error loading overview:", e);
    }
}

function renderOverviewCharts(data) {
    const isDark = document.body.getAttribute('data-theme') === 'dark';
    const textColor = isDark ? '#f9fafb' : '#1f2937';

    // 1. National Trend (Line)
    new Chart(document.getElementById('ovTrendChart').getContext('2d'), {
        type: 'line',
        data: {
            labels: data.national_trend.map(d => d.date),
            datasets: [{
                label: 'National Avg AQI',
                data: data.national_trend.map(d => d.aqi),
                borderColor: '#6366f1',
                tension: 0.4,
                fill: true,
                backgroundColor: 'rgba(99, 102, 241, 0.1)'
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { labels: { color: textColor } } },
            scales: {
                x: { ticks: { color: textColor } },
                y: { ticks: { color: textColor } }
            }
        }
    });

    // 2. Distribution (Donut)
    new Chart(document.getElementById('ovDistributionChart').getContext('2d'), {
        type: 'doughnut',
        data: {
            labels: Object.keys(data.aqi_distribution),
            datasets: [{
                data: Object.values(data.aqi_distribution),
                backgroundColor: ['#10b981', '#34d399', '#fbbf24', '#f59e0b', '#ef4444', '#7f1d1d']
            }]
        },
        options: {
            responsive: true,
            plugins: { legend: { position: 'right', labels: { color: textColor } } }
        }
    });

    // 3. State-wise (Horizontal Bar)
    new Chart(document.getElementById('ovStateChart').getContext('2d'), {
        type: 'bar',
        data: {
            labels: Object.keys(data.state_wise_avg),
            datasets: [{
                label: 'Avg Pollutant',
                data: Object.values(data.state_wise_avg),
                backgroundColor: '#8b5cf6'
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            plugins: { legend: { display: false } },
            scales: {
                x: { ticks: { color: textColor } },
                y: { ticks: { color: textColor } }
            }
        }
    });
}

// Comparison Logic
window.compareCities = async function () {
    const c1 = document.getElementById('comp-city-1').value;
    const c2 = document.getElementById('comp-city-2').value;
    const pol = document.getElementById('comp-pollutant').value;

    if (!c1 || !c2) {
        alert("Please select both cities to compare.");
        return;
    }

    try {
        const res = await fetch(`/api/compare?city1=${c1}&city2=${c2}&pollutant=${pol}`);
        const data = await res.json();

        if (data.error) {
            alert(data.error);
            return;
        }

        document.getElementById('comp-results').style.display = 'block';

        // Update cards
        document.getElementById('res-city-1').textContent = c1;
        document.getElementById('val-city-1').textContent = data.city1.value;
        document.getElementById('res-city-2').textContent = c2;
        document.getElementById('val-city-2').textContent = data.city2.value;

        document.getElementById('comp-insight-text').textContent = data.insight;

        // Render Comparison Chart
        const ctx = document.getElementById('comparisonChart').getContext('2d');
        if (window.compChart instanceof Chart) window.compChart.destroy();

        window.compChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: [c1, c2],
                datasets: [{
                    label: `${pol} Concentration`,
                    data: [data.city1.value, data.city2.value],
                    backgroundColor: ['#6366f1', '#ec4899']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    y: { beginAtZero: true }
                }
            }
        });

    } catch (e) {
        console.error("Comparison error:", e);
    }
};

// Map
let map;
async function loadMap() {
    if (map) {
        setTimeout(() => map.invalidateSize(), 100);
        return;
    }

    // Default to Center of India
    map = L.map('leaflet-map').setView([20.5937, 78.9629], 5);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);

    try {
        const res = await fetch('/api/map');
        const locations = await res.json();

        locations.forEach(loc => {
            if (loc.lat && loc.lon) {
                // Color marker based on AQI
                let color = 'green';
                if (loc.aqi > 50) color = 'yellow';
                if (loc.aqi > 100) color = 'orange';
                if (loc.aqi > 200) color = 'red';
                if (loc.aqi > 300) color = 'purple';

                const circle = L.circleMarker([loc.lat, loc.lon], {
                    color: color,
                    fillColor: color,
                    fillOpacity: 0.5,
                    radius: 8
                }).addTo(map);

                circle.bindTooltip(`<b>${loc.city}</b><br>AQI: ${loc.aqi}<br>Main: ${loc.main_pollutant}`);
            }
        });
    } catch (e) {
        console.error("Error loading map:", e);
    }
}

// Data Loading Specifics
async function loadCities() {
    const res = await fetch('/api/cities');
    const cities = await res.json();
    const select = document.getElementById('pred-city-select');
    const comp1 = document.getElementById('comp-city-1');
    const comp2 = document.getElementById('comp-city-2');

    cities.forEach(city => {
        // Validation check for empty strings
        if (!city) return;

        const opt = document.createElement('option');
        opt.value = city;
        opt.innerText = city;
        select.appendChild(opt);

        const opt1 = opt.cloneNode(true);
        comp1.appendChild(opt1);

        const opt2 = opt.cloneNode(true);
        comp2.appendChild(opt2);
    });
}

// Predictions
// Enhanced Predictions
window.fetchPredictions = async function () {
    const city = document.getElementById('pred-city-select').value;
    const horizon = document.getElementById('pred-horizon').value;

    if (!city) {
        alert("Please select a city!");
        return;
    }

    try {
        const res = await fetch(`/api/predictions?city=${city}&horizon=${horizon}`);
        const data = await res.json();
        const forecast = data.forecast;
        const kpi = data.kpi;

        // 1. Update KPIs
        animateValue('kpi-pred-avg', kpi.avg_aqi);
        animateValue('kpi-pred-max', kpi.max_aqi);
        animateValue('kpi-pred-min', kpi.min_aqi);

        const catEl = document.querySelector('#kpi-pred-cat .value');
        catEl.innerText = kpi.category;
        document.getElementById('kpi-pred-cat').setAttribute('data-cat', kpi.category);

        // 2. Render Main Chart (AQI)
        renderMainChart(forecast, 'predMainChart', 'AQI Forecast', 'aqi', '#6366f1');

        // 3. Render Pollutant Charts
        renderMiniChart(forecast, 'chartPM25', 'PM2.5', 'pm25', '#10b981');
        renderMiniChart(forecast, 'chartPM10', 'PM10', 'pm10', '#f59e0b');
        renderMiniChart(forecast, 'chartNO2', 'NO2', 'no2', '#ef4444');
        renderMiniChart(forecast, 'chartCO', 'CO', 'co', '#8b5cf6');

        // 4. Update Panels
        const insightsList = document.getElementById('pred-insights-list');
        insightsList.innerHTML = data.insights.map(i => `<li>${i}</li>`).join('');

        document.getElementById('adv-mask').innerText = data.health_advisory.mask;
        document.getElementById('adv-outdoor').innerText = data.health_advisory.outdoor;
        document.getElementById('adv-sensitive').innerText = data.health_advisory.sensitive;

    } catch (e) {
        console.error("Prediction error:", e);
        alert("Failed to fetch predictions.");
    }
};

function animateValue(id, value) {
    const obj = document.querySelector(`#${id} .value`);
    let start = 0;
    const end = parseInt(value);
    if (start === end) return;
    let range = end - start;
    let current = start;
    let increment = end > start ? 1 : -1;
    let stepTime = Math.abs(Math.floor(1000 / range));

    // Fallback for large ranges
    if (stepTime === 0) stepTime = 1;

    let timer = setInterval(function () {
        current += increment;
        obj.innerHTML = current;
        if (current == end) {
            clearInterval(timer);
        }
    }, stepTime);
}

const charts = {};

function renderMainChart(data, canvasId, label, key, color) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    const isDark = document.body.getAttribute('data-theme') === 'dark';
    const textColor = isDark ? '#f9fafb' : '#1f2937';

    if (charts[canvasId]) charts[canvasId].destroy();

    charts[canvasId] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.map(d => d.date),
            datasets: [{
                label: label,
                data: data.map(d => d[key]),
                borderColor: color,
                backgroundColor: color + '20', // transparent hex
                fill: true,
                tension: 0.4,
                pointRadius: 4,
                pointHoverRadius: 6
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: textColor } },
                tooltip: { mode: 'index', intersect: false }
            },
            scales: {
                x: { ticks: { color: textColor } },
                y: { ticks: { color: textColor }, beginAtZero: false } // Auto-scale
            },
            interaction: { mode: 'nearest', axis: 'x', intersect: false }
        }
    });
}

function renderMiniChart(data, canvasId, label, key, color) {
    const ctx = document.getElementById(canvasId).getContext('2d');
    const isDark = document.body.getAttribute('data-theme') === 'dark';

    if (charts[canvasId]) charts[canvasId].destroy();

    charts[canvasId] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: data.map(d => d.date),
            datasets: [{
                label: label,
                data: data.map(d => d[key]),
                borderColor: color,
                borderWidth: 2,
                tension: 0.4,
                pointRadius: 0,
                pointHoverRadius: 4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { display: false },
                y: { display: false }
            }
        }
    });
}

// Clustering
async function loadClustering() {
    const res = await fetch('/api/clustering');
    const data = await res.json();

    const ctx = document.getElementById('clusterChart').getContext('2d');
    if (window.clusterChart instanceof Chart) window.clusterChart.destroy();

    const datasets = [];
    const clusters = [...new Set(data.map(d => d.cluster))];
    const colors = ['#10b981', '#f59e0b', '#ef4444'];

    clusters.forEach((clusterId, idx) => {
        datasets.push({
            label: `Cluster ${clusterId}`,
            data: data.filter(d => d.cluster === clusterId).map(d => ({
                x: d.features['PM2.5'] || 0,
                y: d.features['PM10'] || 0
            })),
            backgroundColor: colors[idx % colors.length]
        });
    });

    window.clusterChart = new Chart(ctx, {
        type: 'scatter',
        data: { datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                x: { title: { display: true, text: 'PM2.5' } },
                y: { title: { display: true, text: 'PM10' } }
            },
            plugins: {
                title: { display: true, text: 'City Clusters (PM2.5 vs PM10)' }
            }
        }
    });
}

// Anomalies
async function loadAnomalies() {
    const container = document.getElementById('anomaly-container');
    container.innerHTML = 'Loading...';

    const res = await fetch('/api/anomalies');
    const data = await res.json();

    container.innerHTML = '';

    if (data.length === 0) {
        container.innerHTML = '<p>No anomalies detected.</p>';
        return;
    }

    data.forEach(item => {
        const div = document.createElement('div');
        div.className = 'anomaly-card';
        div.innerHTML = `
            <div class="anomaly-header">
                <span class="anomaly-city">${item.city}</span>
                <span class="severity-badge">${item.severity}</span>
            </div>
            <p>${item.reason}</p>
        `;
        container.appendChild(div);
    });
}

// Stats
async function loadStats() {
    const res = await fetch('/api/stats');
    const data = await res.json();

    new Chart(document.getElementById('pm25Chart').getContext('2d'), {
        type: 'bar',
        data: {
            labels: data.pm25_ranking.map(d => d.city),
            datasets: [{
                label: 'Avg PM2.5',
                data: data.pm25_ranking.map(d => d.value),
                backgroundColor: '#6366f1'
            }]
        },
        options: { indexAxis: 'y' }
    });

    new Chart(document.getElementById('pm10Chart').getContext('2d'), {
        type: 'bar',
        data: {
            labels: data.pm10_ranking.map(d => d.city),
            datasets: [{
                label: 'Avg PM10',
                data: data.pm10_ranking.map(d => d.value),
                backgroundColor: '#8b5cf6'
            }]
        },
        options: { indexAxis: 'y' }
    });
}
