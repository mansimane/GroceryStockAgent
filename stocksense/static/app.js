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
        renderInventory(data.items);
    } catch (err) {
        console.error('Failed to refresh inventory:', err);
    }
}

async function refreshGroceryList() {
    try {
        const resp = await fetch('/api/grocery-list');
        const data = await resp.json();
        renderGroceryList(data.items);
        document.getElementById('grocery-count').textContent = `${data.total} items`;
    } catch (err) {
        console.error('Failed to refresh grocery list:', err);
    }
}

// ── Render Functions ──

function isOutOfStock(item) {
    if (!item.essential) return false;
    return item.quantity < (item.threshold || 3);
}

function renderInventory(items) {
    const inStockBody = document.getElementById('instock-body');
    const outBody = document.getElementById('outofstock-body');
    const inStockCount = document.getElementById('instock-count');
    const outCount = document.getElementById('outofstock-count');

    const inStock = items.filter(i => !isOutOfStock(i));
    const outOfStock = items.filter(i => isOutOfStock(i));

    // In Stock table
    if (!inStock.length) {
        inStockBody.innerHTML = '<tr><td colspan="3" class="py-8 text-center text-gray-500">No items yet. Upload a fridge photo to get started.</td></tr>';
    } else {
        inStockBody.innerHTML = inStock.map(item => `
            <tr class="border-b border-gray-700 hover:bg-gray-700/30">
                <td class="py-2.5 px-3 font-medium">${item.name}</td>
                <td class="py-2.5 px-3 text-center text-green-400">${item.quantity}</td>
                <td class="py-2.5 px-3 text-center text-gray-400">${item.location}</td>
            </tr>
        `).join('');
    }
    inStockCount.textContent = `${inStock.length} items`;

    // Out of Stock list
    if (!outOfStock.length) {
        outBody.innerHTML = '<p class="text-gray-500 text-center py-8">All essentials stocked!</p>';
    } else {
        outBody.innerHTML = outOfStock.map(item => `
            <div class="flex items-center justify-between py-2.5 border-b border-gray-700">
                <div>
                    <p class="font-medium text-white">${item.name}</p>
                    <p class="text-xs text-gray-400">${item.location}</p>
                </div>
                <span class="px-2 py-0.5 rounded-full text-xs font-bold ${item.quantity === 0 ? 'bg-red-900/50 text-red-400' : 'bg-yellow-900/50 text-yellow-400'}">
                    ${item.quantity === 0 ? 'OUT' : 'LOW (' + item.quantity + ')'}
                </span>
            </div>
        `).join('');
    }
    outCount.textContent = `${outOfStock.length} items`;
}

function renderGroceryList(items) {
    const container = document.getElementById('grocery-body');
    if (!items.length) {
        container.innerHTML = '<p class="text-gray-500 text-center py-8">All stocked up! Nothing to buy.</p>';
        return;
    }
    container.innerHTML = items.map(item => `
        <div class="flex items-center justify-between py-2.5 border-b border-gray-700 grocery-item" data-id="${item.id}">
            <div class="flex items-center gap-3">
                <button onclick="markPurchased(${item.id}, this)" class="w-5 h-5 rounded border-2 border-green-400 hover:bg-green-400/20 flex-shrink-0 transition-colors"></button>
                <div>
                    <p class="font-medium text-white">${item.item_name}</p>
                    <p class="text-xs text-gray-400">Need ${item.needed_quantity} more</p>
                </div>
            </div>
        </div>
    `).join('');
}

// ── Actions ──

async function markPurchased(id, btn) {
    try {
        const resp = await fetch(`/api/grocery-list/${id}`, { method: 'PATCH' });
        if (resp.ok) {
            const item = btn.closest('.grocery-item');
            item.style.opacity = '0.3';
            item.style.textDecoration = 'line-through';
            setTimeout(() => refreshGroceryList(), 500);
        }
    } catch (err) {
        console.error('Failed to mark purchased:', err);
    }
}
