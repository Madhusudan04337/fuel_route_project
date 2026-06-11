/**
 * FuelRoute Application JS
 * Handles Map, API interaction, and UI rendering.
 */

// --- SECTION 1: Map Initialization ---
let routeMap;
let routeLayer;
let stopMarkers = [];

function initMap() {
    // Center of USA
    const center = [39.5, -98.35];
    routeMap = L.map('map').setView(center, 4);

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(routeMap);
}

// --- SECTION 2: Form Handling ---
const routeForm = document.getElementById('route-form');
const startInput = document.getElementById('start-input');
const endInput = document.getElementById('end-input');
const loadingState = document.getElementById('loading-state');
const errorState = document.getElementById('error-state');
const errorMessage = document.getElementById('error-message');
const resultsSection = document.getElementById('results-section');
const submitBtn = routeForm.querySelector('button[type="submit"]');

routeForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const start = startInput.value.trim();
    const end = endInput.value.trim();

    // Reset UI
    errorState.classList.add('hidden');
    resultsSection.classList.add('hidden');
    clearInputErrors();

    // Client-side Validation
    let hasError = false;
    if (!start.includes(',')) {
        showInputError(startInput, "Use format: City, ST");
        hasError = true;
    }
    if (!end.includes(',')) {
        showInputError(endInput, "Use format: City, ST");
        hasError = true;
    }

    if (hasError) return;

    // Start loading
    loadingState.classList.remove('hidden');
    submitBtn.disabled = true;
    submitBtn.classList.add('opacity-50', 'cursor-not-allowed');

    try {
        await fetchRoute(start, end);
    } finally {
        loadingState.classList.add('hidden');
        submitBtn.disabled = false;
        submitBtn.classList.remove('opacity-50', 'cursor-not-allowed');
    }
});

function showInputError(el, msg) {
    el.classList.add('border-red-500', 'bg-red-50');
    const err = document.createElement('p');
    err.className = 'text-red-500 text-xs mt-1 ml-1 input-error-msg';
    err.innerText = msg;
    el.parentNode.appendChild(err);
}

function clearInputErrors() {
    document.querySelectorAll('.input-error-msg').forEach(e => e.remove());
    [startInput, endInput].forEach(el => el.classList.remove('border-red-500', 'bg-red-50'));
}

// --- SECTION 3: API Interaction ---
async function fetchRoute(start, end) {
    const url = `/api/route/?start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`;
    
    try {
        const response = await fetch(url);
        const data = await response.json();

        if (response.ok) {
            renderResults(data);
        } else {
            showError(data.error || "An unexpected error occurred.");
        }
    } catch (err) {
        showError("Network error — please check your connection.");
    }
}

function showError(msg) {
    errorMessage.innerText = msg;
    errorState.classList.remove('hidden');
    errorState.scrollIntoView({ behavior: 'smooth' });
}

// --- SECTION 4: Rendering Results ---
function renderResults(data) {
    resultsSection.classList.remove('hidden');

    // 1. Clear previous map state
    if (routeLayer) routeMap.removeLayer(routeLayer);
    stopMarkers.forEach(m => routeMap.removeLayer(m));
    stopMarkers = [];

    // 2. Draw Route Polyline
    // GeoJSON [lon, lat] -> Leaflet [lat, lon]
    const coordinates = data.route_geometry.coordinates.map(pt => [pt[1], pt[0]]);
    routeLayer = L.polyline(coordinates, { color: '#0f172a', weight: 4 }).addTo(routeMap);
    routeMap.fitBounds(routeLayer.getBounds(), { padding: [20, 20] });

    // 3. Add Stop Markers
    data.fuel_stops.forEach(stop => {
        if (stop.warning) return; // Skip warning markers

        const marker = L.marker([stop.lat, stop.lon]).addTo(routeMap);
        marker.bindPopup(`
            <div class="font-sans">
                <p class="font-bold text-sm">${stop.name}</p>
                <p class="text-xs text-gray-600">${stop.city}, ${stop.state}</p>
                <hr class="my-1">
                <p class="text-xs"><b>Price:</b> $${stop.price_per_gallon.toFixed(3)}/gal</p>
                <p class="text-xs"><b>Refuel:</b> ${stop.gallons_needed.toFixed(1)} gal ($${stop.stop_cost_usd.toFixed(2)})</p>
            </div>
        `);
        stopMarkers.push(marker);
    });

    // 4. Update Summary Card
    document.getElementById('sum-distance').innerText = `${data.total_distance_miles} mi`;
    document.getElementById('sum-cost').innerText = `$${data.total_fuel_cost_usd.toFixed(2)}`;
    const cacheBadge = document.getElementById('cache-badge');
    data.cached ? cacheBadge.classList.remove('hidden') : cacheBadge.classList.add('hidden');

    // 5. Update Stops List
    const listContainer = document.getElementById('stops-list');
    listContainer.innerHTML = '';

    data.fuel_stops.forEach(stop => {
        const item = document.createElement('div');
        item.className = 'bg-white p-4 rounded-xl border border-brand-100 shadow-sm hover:border-brand-500 transition-colors';
        
        if (stop.warning) {
            item.innerHTML = `
                <div class="flex gap-3 text-amber-600">
                    <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" /></svg>
                    <p class="text-sm font-medium">${stop.warning}</p>
                </div>
            `;
        } else {
            item.innerHTML = `
                <div class="flex justify-between items-start">
                    <div>
                        <p class="text-xs font-bold text-brand-500 uppercase">#${stop.sequence} — Stop</p>
                        <p class="font-bold text-brand-900">${stop.name}</p>
                        <p class="text-xs text-brand-600">${stop.city}, ${stop.state}</p>
                    </div>
                    <div class="text-right">
                        <p class="font-black text-brand-900">$${stop.stop_cost_usd.toFixed(2)}</p>
                        <p class="text-[10px] text-brand-500">$${stop.price_per_gallon.toFixed(3)}/gal</p>
                    </div>
                </div>
                <div class="mt-2 pt-2 border-t border-brand-50 flex justify-between text-[11px] text-brand-500">
                    <span>Segment: ${stop.miles_from_last_stop} mi</span>
                    <span>Fuel: ${stop.gallons_needed} gal</span>
                </div>
            `;
        }
        listContainer.appendChild(item);
    });

    // --- SECTION 5: Mobile UX ---
    if (window.innerWidth < 768) {
        resultsSection.scrollIntoView({ behavior: 'smooth' });
    }
}

// Initialize on load
document.addEventListener('DOMContentLoaded', () => {
    initMap();
    
    // Set map height based on screen
    const mapEl = document.getElementById('map');
    if (window.innerWidth < 768) {
        mapEl.style.height = '300px';
    } else {
        mapEl.style.height = '450px';
    }
});
