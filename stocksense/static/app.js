// ── File Upload & Scan ──

const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const uploadIdle = document.getElementById('upload-idle');
const uploadLoading = document.getElementById('upload-loading');
const scanMessage = document.getElementById('scan-message');

dropZone.addEventListener('click', () => fileInput.click());

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('dragover');
});

dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('dragover');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file) uploadFile(file);
});

fileInput.addEventListener('change', (e) => {
    const file = e.target.files[0];
    if (file) uploadFile(file);
});

async function uploadFile(file) {
    // Validate
    const allowed = ['image/jpeg', 'image/png', 'image/webp'];
    if (!allowed.includes(file.type)) {
        showMessage('Please upload a JPEG, PNG, or WebP image.', 'error');
        return;
    }
    if (file.size > 10 * 1024 * 1024) {
        showMessage('Image too large. Max 10MB.', 'error');
        return;
    }

    // Show loading
    uploadIdle.classList.add('hidden');
    uploadLoading.classList.remove('hidden');
    scanMessage.classList.add('hidden');

    const formData = new FormData();
    formData.append('file', file);

    try {
        const resp = await fetch('/api/scan', { method: 'POST', body: formData });
        const data = await resp.json();

        if (!resp.ok) {
            showMessage(data.detail || 'Scan failed. Try again.', 'error');
            return;
        }

        showMessage(data.message, data.status === 'success' ? 'success' : 'warning');

        // Show uploaded image
        if (data.image_url) {
            const preview = document.getElementById('image-preview');
            const img = document.getElementById('preview-img');
            img.src = data.image_url;
            preview.classList.remove('hidden');
        }

        refreshData();
    } catch (err) {
        showMessage('Network error. Check your connection.', 'error');
    } finally {
        uploadIdle.classList.remove('hidden');
        uploadLoading.classList.add('hidden');
        fileInput.value = '';
    }
}

function showMessage(text, type) {
    scanMessage.classList.remove('hidden', 'bg-green-900/50', 'text-green-300',
        'bg-red-900/50', 'text-red-300', 'bg-yellow-900/50', 'text-yellow-300');

    if (type === 'success') {
        scanMessage.classList.add('bg-green-900/50', 'text-green-300');
    } else if (type === 'error') {
        scanMessage.classList.add('bg-red-900/50', 'text-red-300');
    } else {
        scanMessage.classList.add('bg-yellow-900/50', 'text-yellow-300');
    }
    scanMessage.textContent = text;
}

// ── Refresh Data ──

async function refreshData() {
    await Promise.all([refreshInventory(), refreshGroceryList()]);
}

async function refreshInventory() {
    try {
        const resp = await fetch('/api/inventory');
        const data = await resp.json();
        renderDetectedItems(data.items);
    } catch (err) {
        console.error('Failed to refresh inventory:', err);
    }
}

async function refreshGroceryList() {
    try {
        const resp = await fetch('/api/grocery-list');
        const data = await resp.json();
        renderGroceryList(data.items);
        document.getElementById('grocery-count').textContent = `${data.total} to buy`;
    } catch (err) {
        console.error('Failed to refresh grocery list:', err);
    }
}

// ── Render detected items ──

function renderDetectedItems(items) {
    const inStockDiv = document.getElementById('in-stock');
    const countEl = document.getElementById('item-count');
    if (countEl) countEl.textContent = `${items.length} items`;
    
    if (!items.length) {
        inStockDiv.innerHTML = '<p class="text-gray-500 text-center py-4">Upload a photo to see what you have</p>';
        return;
    }
    
    inStockDiv.innerHTML = items.map(item => `
        <div class="flex items-center justify-between bg-green-900/20 rounded-lg p-3 border border-green-800/30">
            <div class="flex items-center gap-3">
                <span class="text-2xl">${getItemEmoji(item.name)}</span>
                <div>
                    <p class="font-medium text-white capitalize">${item.name}</p>
                    <p class="text-xs text-gray-400">Qty: ${item.quantity} • ${item.location}</p>
                </div>
            </div>
            <span class="text-green-400 font-bold text-lg">${item.quantity}</span>
        </div>
    `).join('');
}

function getItemEmoji(itemName) {
    const name = itemName.toLowerCase();
    const emojis = {
        'milk': '🥛', 'eggs': '🥚', 'egg': '🥚', 'egg whites': '🥚',
        'bread': '🍞', 'butter': '🧈', 'cheese': '🧀',
        'apple': '🍎', 'apples': '🍎',
        'banana': '🍌', 'bananas': '🍌',
        'tomato': '🍅', 'tomatoes': '🍅',
        'onion': '🧅', 'onions': '🧅',
        'potato': '🥔', 'potatoes': '🥔',
        'pepper': '�', 'peppers': '�',
        'grape': '🍇', 'grapes': '�',
        'lettuce': '�', 'salad': '�',
        'yogurt': '🥛', 'strawberry': '�',
        'chicken': '🍗', 'meat': '🥩', 'fish': '🐟',
        'carrot': '🥕', 'carrots': '🥕',
        'orange': '🍊', 'lemon': '🍋',
        'water': '💧', 'juice': '�',
    };
    return emojis[name] || '📦';
}

// ── Render Functions ──

function renderGroceryList(items) {
    const container = document.getElementById('grocery-body');
    if (!items.length) {
        container.innerHTML = '<p class="text-gray-500 text-center py-8">Upload a photo first.</p>';
        return;
    }
    container.innerHTML = items.map(item => {
        if (item.have) {
            return `
            <div class="flex items-center justify-between py-2.5 border-b border-gray-700/50">
                <div class="flex items-center gap-3">
                    <span class="text-xl">${getItemEmoji(item.name)}</span>
                    <p class="font-medium text-gray-500 capitalize line-through">${item.name}</p>
                </div>
                <span class="text-green-400 font-bold">✓ Have</span>
            </div>`;
        } else {
            return `
            <div class="flex items-center justify-between py-2.5 border-b border-gray-700/50">
                <div class="flex items-center gap-3">
                    <span class="text-xl">${getItemEmoji(item.name)}</span>
                    <p class="font-medium text-white capitalize">${item.name}</p>
                </div>
                <span class="text-red-400 font-bold text-sm">Need to buy</span>
            </div>`;
        }
    }).join('');
}

// ── Actions ──

// Load data on page startup
refreshData();
