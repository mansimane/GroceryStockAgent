// ── Robot Demo: Enhanced Future Vision Panel ──

class RobotDemo {
    constructor() {
        this.container = document.getElementById('robot-demo');
        this.isRunning = false;
        this.currentStep = 0;
        this.detectedItems = [];
        
        // Animation states
        this.robotPosition = { x: 0, y: 0 };
        this.fridgeOpen = false;
        this.cameraScanning = false;
        this.itemsHighlighted = false;
        
        // Enhanced items for demo
        this.demoItems = [
            { name: 'Milk', emoji: '🥛', quantity: 2, color: 'bg-blue-400' },
            { name: 'Eggs', emoji: '🥚', quantity: 6, color: 'bg-yellow-200' },
            { name: 'Apples', emoji: '🍎', quantity: 3, color: 'bg-red-400' },
            { name: 'Cheese', emoji: '🧀', quantity: 1, color: 'bg-yellow-400' }
        ];
        
        this.init();
    }
    
    init() {
        this.renderDemoPanel();
        this.bindEvents();
    }
    
    renderDemoPanel() {
        this.container.innerHTML = `
            <div class="bg-card rounded-xl p-5">
                <div class="flex items-center justify-between mb-4">
                    <h2 class="text-xl font-semibold text-accent-blue">🤖 Future Vision: Robot Assistant</h2>
                    <span class="text-xs text-gray-400 bg-blue-900/30 px-2 py-1 rounded">Concept Demo</span>
                </div>
                
                <!-- Progress Steps -->
                <div class="mb-4 flex items-center justify-between">
                    <div class="flex-1 flex items-center space-x-2">
                        ${this.renderProgressSteps()}
                    </div>
                </div>
                
                <!-- Robot Visualization -->
                <div class="bg-dark/50 rounded-lg p-4 mb-4 relative overflow-hidden" style="height: 320px;">
                    <div id="robot-scene" class="relative w-full h-full">
                        <!-- Robot -->
                        <div id="robot" class="absolute transition-all duration-1000 ease-in-out" style="left: 20px; bottom: 20px;">
                            <div class="text-5xl filter drop-shadow-lg">🤖</div>
                            <div class="text-xs text-center text-gray-400 mt-1 font-semibold">K1 Robot</div>
                        </div>
                        
                        <!-- Fridge -->
                        <div id="fridge" class="absolute transition-all duration-500" style="right: 40px; bottom: 20px;">
                            <div class="relative">
                                <div id="fridge-body" class="w-20 h-28 bg-gray-300 rounded-lg border-2 border-gray-400 relative overflow-hidden shadow-lg">
                                    <!-- Fridge Door -->
                                    <div id="fridge-door" class="absolute inset-0 bg-gradient-to-br from-gray-200 to-gray-300 border-2 border-gray-400 transition-all duration-500 flex items-center justify-center">
                                        <div class="text-gray-600 text-xs font-bold">HANDLE</div>
                                    </div>
                                    <!-- Fridge Interior (hidden when closed) -->
                                    <div id="fridge-interior" class="absolute inset-0 bg-gradient-to-br from-white to-gray-50 p-2 hidden">
                                        <div class="grid grid-cols-2 gap-2">
                                            ${this.renderFridgeItems()}
                                        </div>
                                    </div>
                                </div>
                                <div class="text-xs text-center text-gray-400 mt-2 font-semibold">Smart Fridge</div>
                            </div>
                        </div>
                        
                        <!-- Camera Scan Effect -->
                        <div id="scan-effect" class="absolute inset-0 pointer-events-none opacity-0 transition-opacity duration-300">
                            <div class="scan-line"></div>
                            <div class="scan-grid"></div>
                        </div>
                        
                        <!-- AI Processing Overlay -->
                        <div id="ai-processing" class="absolute inset-0 bg-black/60 flex items-center justify-center opacity-0 pointer-events-none transition-opacity duration-500">
                            <div class="text-center">
                                <div class="text-3xl mb-2">🧠</div>
                                <div class="text-accent text-sm font-bold">AI Processing...</div>
                                <div class="text-gray-300 text-xs mt-1">Analyzing items with Vision Model</div>
                            </div>
                        </div>
                        
                        <!-- Status Message -->
                        <div id="robot-status" class="absolute top-2 left-2 text-sm text-accent-blue font-bold bg-dark/90 px-3 py-1 rounded-full border border-accent-blue/30">
                            1️⃣ Ready
                        </div>
                        
                        <!-- Detected Items Panel -->
                        <div id="detected-panel" class="absolute bottom-2 left-2 right-2 bg-dark/95 rounded-lg p-3 hidden border border-accent/30">
                            <div class="text-accent font-bold text-sm mb-2 flex items-center">
                                <span class="mr-1">🛒</span> Detected Items:
                            </div>
                            <div id="detected-list" class="space-y-1"></div>
                            <div class="mt-2 pt-2 border-t border-gray-600">
                                <div class="text-xs text-gray-400">✅ Inventory Updated</div>
                                <div class="text-xs text-gray-400">📋 Grocery List Refreshed</div>
                            </div>
                        </div>
                    </div>
                </div>
                
                <!-- Controls -->
                <div class="flex gap-2">
                    <button id="start-robot-demo" class="flex-1 bg-gradient-to-r from-accent-blue to-blue-600 hover:from-blue-600 hover:to-blue-700 text-white px-4 py-3 rounded-lg text-sm font-bold transition-all transform hover:scale-105 shadow-lg">
                        🚀 Start Robot Scan
                    </button>
                    <button id="reset-robot-demo" class="px-4 py-3 bg-gray-600 hover:bg-gray-500 text-white rounded-lg text-sm font-bold transition-colors">
                        Reset
                    </button>
                </div>
                
                <!-- Demo Info -->
                <div class="mt-3 text-xs text-gray-400 bg-dark/30 rounded p-3 border border-gray-700">
                    <div class="flex items-start space-x-2">
                        <span class="text-green-400">💡</span>
                        <div>
                            <strong>Future Vision:</strong> SoloTech robot autonomously scans your fridge and updates inventory in real-time.
                            <br>Current demo shows the complete workflow with AI-powered item detection.
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        this.addStyles();
    }
    
    bindEvents() {
        document.getElementById('start-robot-demo').addEventListener('click', () => this.startDemo());
        document.getElementById('reset-robot-demo').addEventListener('click', () => this.resetDemo());
    }
    
    renderProgressSteps() {
        const steps = [
            { emoji: '🤖', text: 'Approach', active: false },
            { emoji: '🧊', text: 'Open', active: false },
            { emoji: '📷', text: 'Scan', active: false },
            { emoji: '🧠', text: 'AI Detect', active: false },
            { emoji: '🛒', text: 'Update', active: false }
        ];
        
        return steps.map((step, index) => `
            <div class="progress-step flex flex-col items-center" data-step="${index}">
                <div class="w-8 h-8 rounded-full bg-gray-700 flex items-center justify-center text-xs mb-1 transition-all duration-300" id="step-${index}">
                    ${step.emoji}
                </div>
                <div class="text-xs text-gray-400">${step.text}</div>
            </div>
        `).join('');
    }
    
    renderFridgeItems() {
        return this.demoItems.map((item, index) => `
            <div class="w-4 h-4 ${item.color} rounded-lg item-block shadow-md" data-item="${item.name.toLowerCase()}" data-emoji="${item.emoji}">
                <div class="w-full h-full flex items-center justify-center text-xs">${item.emoji}</div>
            </div>
        `).join('');
    }
    
    addStyles() {
        if (!document.getElementById('robot-demo-styles')) {
            const style = document.createElement('style');
            style.id = 'robot-demo-styles';
            style.textContent = `
                .scan-line {
                    position: absolute;
                    top: 0;
                    left: 0;
                    right: 0;
                    height: 3px;
                    background: linear-gradient(90deg, transparent, #00d47e, transparent);
                    animation: scan 2s linear infinite;
                    box-shadow: 0 0 10px #00d47e;
                }
                @keyframes scan {
                    0% { top: 0%; }
                    100% { top: 100%; }
                }
                .scan-grid {
                    position: absolute;
                    top: 0;
                    left: 0;
                    right: 0;
                    bottom: 0;
                    background-image: 
                        linear-gradient(rgba(0, 212, 126, 0.1) 1px, transparent 1px),
                        linear-gradient(90deg, rgba(0, 212, 126, 0.1) 1px, transparent 1px);
                    background-size: 20px 20px;
                    animation: grid-pulse 1s ease-in-out infinite;
                }
                @keyframes grid-pulse {
                    0%, 100% { opacity: 0.3; }
                    50% { opacity: 0.6; }
                }
                .item-block {
                    transition: all 0.3s ease;
                    transform: scale(1);
                }
                .item-block.detected {
                    transform: scale(1.3);
                    box-shadow: 0 0 15px #00d47e, 0 0 30px rgba(0, 212, 126, 0.5);
                    animation: detected-pulse 0.6s ease-in-out;
                }
                @keyframes detected-pulse {
                    0%, 100% { transform: scale(1.3); }
                    50% { transform: scale(1.5); }
                }
                .progress-step.active .w-8 {
                    background: linear-gradient(135deg, #00d47e, #0096ff);
                    box-shadow: 0 0 15px rgba(0, 212, 126, 0.5);
                }
                .progress-step.completed .w-8 {
                    background: #00d47e;
                }
                .detected-item {
                    animation: slide-in 0.3s ease-out;
                }
                @keyframes slide-in {
                    from { 
                        opacity: 0; 
                        transform: translateX(-20px);
                    }
                    to { 
                        opacity: 1; 
                        transform: translateX(0);
                    }
                }
            `;
            document.head.appendChild(style);
        }
    }
    
    async startDemo() {
        if (this.isRunning) return;
        
        this.isRunning = true;
        this.currentStep = 0;
        this.detectedItems = [];
        
        const startBtn = document.getElementById('start-robot-demo');
        const status = document.getElementById('robot-status');
        const robot = document.getElementById('robot');
        const fridgeDoor = document.getElementById('fridge-door');
        const fridgeInterior = document.getElementById('fridge-interior');
        const scanEffect = document.getElementById('scan-effect');
        const aiProcessing = document.getElementById('ai-processing');
        const detectedPanel = document.getElementById('detected-panel');
        
        startBtn.disabled = true;
        startBtn.textContent = '🔄 Scanning...';
        
        try {
            // Step 1: Robot approaches fridge
            this.updateProgressStep(0, 'active');
            status.innerHTML = '1️⃣ 🤖 Robot approaching fridge...';
            robot.style.transform = 'translateX(220px)';
            await this.delay(1500);
            this.updateProgressStep(0, 'completed');
            
            // Step 2: Robot opens fridge door
            this.updateProgressStep(1, 'active');
            status.innerHTML = '2️⃣ 🧊 Opening smart fridge...';
            fridgeDoor.style.transform = 'translateX(-100%)';
            fridgeInterior.classList.remove('hidden');
            await this.delay(1000);
            this.updateProgressStep(1, 'completed');
            
            // Step 3: Camera scans contents
            this.updateProgressStep(2, 'active');
            status.innerHTML = '3️⃣ 📷 Camera scanning contents...';
            scanEffect.style.opacity = '1';
            this.cameraScanning = true;
            await this.delay(2000);
            this.updateProgressStep(2, 'completed');
            
            // Step 4: AI processing
            this.updateProgressStep(3, 'active');
            status.innerHTML = '4️⃣ 🧠 AI detecting food items...';
            aiProcessing.style.opacity = '1';
            await this.delay(1500);
            
            // Highlight detected items
            const items = document.querySelectorAll('.item-block');
            items.forEach((item, index) => {
                setTimeout(() => {
                    item.classList.add('detected');
                    const itemName = item.dataset.item;
                    const itemEmoji = item.dataset.emoji;
                    const itemData = this.demoItems.find(i => i.name.toLowerCase() === itemName);
                    if (itemData) {
                        this.detectedItems.push({ ...itemData, detected: true });
                        this.updateDetectedList();
                    }
                }, index * 300);
            });
            
            await this.delay(items.length * 300 + 800);
            aiProcessing.style.opacity = '0';
            this.updateProgressStep(3, 'completed');
            
            // Step 5: Close fridge and return
            status.innerHTML = '5️⃣ 🛒 Updating inventory...';
            scanEffect.style.opacity = '0';
            fridgeDoor.style.transform = 'translateX(0)';
            setTimeout(() => {
                fridgeInterior.classList.add('hidden');
            }, 500);
            
            // Show detected items panel
            detectedPanel.classList.remove('hidden');
            await this.delay(1000);
            
            // Robot returns
            robot.style.transform = 'translateX(0)';
            await this.delay(1500);
            
            // Complete
            this.updateProgressStep(4, 'completed');
            status.innerHTML = '✅ Scan complete! Inventory updated.';
            
            // Trigger real API call
            await this.triggerRealScan();
            
        } catch (error) {
            status.innerHTML = '❌ Demo failed';
            console.error('Robot demo error:', error);
        } finally {
            this.isRunning = false;
            startBtn.disabled = false;
            startBtn.textContent = '🚀 Start Robot Scan';
        }
    }
    
    updateProgressStep(stepIndex, status) {
        const stepElement = document.getElementById(`step-${stepIndex}`);
        const stepContainer = stepElement.parentElement;
        
        // Remove all classes
        stepContainer.classList.remove('active', 'completed');
        
        // Add new class
        if (status === 'active') {
            stepContainer.classList.add('active');
        } else if (status === 'completed') {
            stepContainer.classList.add('completed');
        }
    }
    
    updateDetectedList() {
        const list = document.getElementById('detected-list');
        list.innerHTML = this.detectedItems.map(item => `
            <div class="detected-item flex items-center justify-between bg-dark/50 rounded px-2 py-1">
                <div class="flex items-center space-x-2">
                    <span class="text-lg">${item.emoji}</span>
                    <span class="text-sm text-white font-medium">${item.name}</span>
                </div>
                <span class="text-xs text-accent font-bold">x${item.quantity}</span>
            </div>
        `).join('');
    }
    
    async triggerRealScan() {
        try {
            const mockItems = this.detectedItems.map(item => ({
                item: item.name,
                quantity: item.quantity,
                location: 'fridge'
            }));
            
            const formData = new FormData();
            formData.append('mock_data', JSON.stringify({
                mock_scan: true,
                items: mockItems
            }));
            
            const response = await fetch('/api/scan', {
                method: 'POST',
                body: formData
            });
            
            if (response.ok) {
                const data = await response.json();
                console.log('Mock scan successful:', data);
                
                // Refresh the inventory display
                if (typeof refreshData === 'function') {
                    await refreshData();
                }
            }
        } catch (error) {
            console.log('Real scan integration not available, demo complete');
        }
    }
    
    resetDemo() {
        const robot = document.getElementById('robot');
        const fridgeDoor = document.getElementById('fridge-door');
        const fridgeInterior = document.getElementById('fridge-interior');
        const scanEffect = document.getElementById('scan-effect');
        const aiProcessing = document.getElementById('ai-processing');
        const detectedPanel = document.getElementById('detected-panel');
        const status = document.getElementById('robot-status');
        const items = document.querySelectorAll('.item-block');
        
        // Reset positions
        robot.style.transform = 'translateX(0)';
        fridgeDoor.style.transform = 'translateX(0)';
        fridgeInterior.classList.add('hidden');
        scanEffect.style.opacity = '0';
        aiProcessing.style.opacity = '0';
        detectedPanel.classList.add('hidden');
        
        // Reset items
        items.forEach(item => item.classList.remove('detected'));
        
        // Reset progress steps
        document.querySelectorAll('.progress-step').forEach(step => {
            step.classList.remove('active', 'completed');
        });
        
        // Reset state
        this.isRunning = false;
        this.currentStep = 0;
        this.detectedItems = [];
        status.innerHTML = '1️⃣ Ready';
        
        const startBtn = document.getElementById('start-robot-demo');
        startBtn.disabled = false;
        startBtn.textContent = '🚀 Start Robot Scan';
    }
    
    delay(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }
}

// Initialize robot demo when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    // Wait a bit for other scripts to load
    setTimeout(() => {
        if (document.getElementById('robot-demo')) {
            window.robotDemo = new RobotDemo();
        }
    }, 100);
});
