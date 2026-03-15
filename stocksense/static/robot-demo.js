// ── Robot Demo: Future Vision Panel ──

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
                
                <!-- Robot Visualization -->
                <div class="bg-dark/50 rounded-lg p-4 mb-4 relative overflow-hidden" style="height: 280px;">
                    <div id="robot-scene" class="relative w-full h-full">
                        <!-- Robot -->
                        <div id="robot" class="absolute transition-all duration-1000 ease-in-out" style="left: 20px; bottom: 20px;">
                            <div class="text-4xl">🤖</div>
                            <div class="text-xs text-center text-gray-400 mt-1">K1 Robot</div>
                        </div>
                        
                        <!-- Fridge -->
                        <div id="fridge" class="absolute transition-all duration-500" style="right: 40px; bottom: 20px;">
                            <div class="relative">
                                <div id="fridge-body" class="w-16 h-24 bg-gray-300 rounded-lg border-2 border-gray-400 relative overflow-hidden">
                                    <!-- Fridge Door -->
                                    <div id="fridge-door" class="absolute inset-0 bg-gray-200 border-2 border-gray-300 transition-all duration-500 flex items-center justify-center">
                                        <div class="text-gray-500 text-xs">Handle</div>
                                    </div>
                                    <!-- Fridge Interior (hidden when closed) -->
                                    <div id="fridge-interior" class="absolute inset-0 bg-gray-100 p-1 hidden">
                                        <div class="grid grid-cols-2 gap-1">
                                            <div class="w-2 h-2 bg-blue-400 rounded item-block" data-item="milk"></div>
                                            <div class="w-2 h-2 bg-green-400 rounded item-block" data-item="lettuce"></div>
                                            <div class="w-2 h-2 bg-yellow-400 rounded item-block" data-item="cheese"></div>
                                            <div class="w-2 h-2 bg-red-400 rounded item-block" data-item="tomato"></div>
                                        </div>
                                    </div>
                                </div>
                                <div class="text-xs text-center text-gray-400 mt-1">Smart Fridge</div>
                            </div>
                        </div>
                        
                        <!-- Camera Scan Effect -->
                        <div id="scan-effect" class="absolute inset-0 pointer-events-none opacity-0 transition-opacity duration-300">
                            <div class="scan-line"></div>
                        </div>
                        
                        <!-- Status Message -->
                        <div id="robot-status" class="absolute top-2 left-2 text-xs text-accent-blue font-mono bg-dark/80 px-2 py-1 rounded">
                            Ready
                        </div>
                        
                        <!-- Detected Items Overlay -->
                        <div id="detected-overlay" class="absolute bottom-2 left-2 right-2 bg-dark/90 rounded p-2 hidden">
                            <div class="text-xs text-accent mb-1">Detected Items:</div>
                            <div id="detected-list" class="flex flex-wrap gap-1"></div>
                        </div>
                    </div>
                </div>
                
                <!-- Controls -->
                <div class="flex gap-2">
                    <button id="start-robot-demo" class="flex-1 bg-accent-blue hover:bg-blue-600 text-white px-3 py-2 rounded-lg text-sm font-medium transition-colors">
                        🚀 Start Robot Scan
                    </button>
                    <button id="reset-robot-demo" class="px-3 py-2 bg-gray-600 hover:bg-gray-500 text-white rounded-lg text-sm font-medium transition-colors">
                        Reset
                    </button>
                </div>
                
                <!-- Integration Note -->
                <div class="mt-3 text-xs text-gray-400 bg-dark/30 rounded p-2">
                    💡 This demonstrates the future SoloTech robot integration. 
                    Current version uses manual photo upload above.
                </div>
            </div>
        `;
        
        // Add CSS for scan effect
        if (!document.getElementById('robot-demo-styles')) {
            const style = document.createElement('style');
            style.id = 'robot-demo-styles';
            style.textContent = `
                .scan-line {
                    position: absolute;
                    top: 0;
                    left: 0;
                    right: 0;
                    height: 2px;
                    background: linear-gradient(90deg, transparent, #00d47e, transparent);
                    animation: scan 2s linear infinite;
                }
                @keyframes scan {
                    0% { top: 0%; }
                    100% { top: 100%; }
                }
                .item-block {
                    transition: all 0.3s ease;
                }
                .item-block.detected {
                    transform: scale(1.2);
                    box-shadow: 0 0 8px #00d47e;
                }
            `;
            document.head.appendChild(style);
        }
    }
    
    bindEvents() {
        document.getElementById('start-robot-demo').addEventListener('click', () => this.startDemo());
        document.getElementById('reset-robot-demo').addEventListener('click', () => this.resetDemo());
    }
    
    async startDemo() {
        if (this.isRunning) return;
        
        this.isRunning = true;
        this.currentStep = 0;
        
        const startBtn = document.getElementById('start-robot-demo');
        const status = document.getElementById('robot-status');
        const robot = document.getElementById('robot');
        const fridgeDoor = document.getElementById('fridge-door');
        const fridgeInterior = document.getElementById('fridge-interior');
        const scanEffect = document.getElementById('scan-effect');
        const detectedOverlay = document.getElementById('detected-overlay');
        
        startBtn.disabled = true;
        startBtn.textContent = '🔄 Running...';
        
        try {
            // Step 1: Robot approaches fridge
            status.textContent = 'Approaching fridge...';
            robot.style.transform = 'translateX(200px)';
            await this.delay(1500);
            
            // Step 2: Robot opens fridge door
            status.textContent = 'Opening fridge...';
            fridgeDoor.style.transform = 'translateX(-100%)';
            fridgeInterior.classList.remove('hidden');
            await this.delay(1000);
            
            // Step 3: Camera scans contents
            status.textContent = 'Scanning contents...';
            scanEffect.style.opacity = '1';
            this.cameraScanning = true;
            await this.delay(2000);
            
            // Step 4: Highlight detected items
            status.textContent = 'Detecting items...';
            const items = document.querySelectorAll('.item-block');
            this.detectedItems = [];
            
            items.forEach((item, index) => {
                setTimeout(() => {
                    item.classList.add('detected');
                    const itemName = item.dataset.item;
                    this.detectedItems.push(itemName);
                    this.updateDetectedList();
                }, index * 200);
            });
            
            await this.delay(items.length * 200 + 500);
            
            // Step 5: Close fridge and return
            status.textContent = 'Closing fridge...';
            scanEffect.style.opacity = '0';
            fridgeDoor.style.transform = 'translateX(0)';
            setTimeout(() => {
                fridgeInterior.classList.add('hidden');
            }, 500);
            await this.delay(1000);
            
            // Step 6: Robot returns to start
            status.textContent = 'Returning to base...';
            robot.style.transform = 'translateX(0)';
            await this.delay(1500);
            
            // Step 7: Complete
            status.textContent = '✅ Scan complete!';
            detectedOverlay.classList.remove('hidden');
            
            // Trigger actual API scan to integrate with real system
            await this.triggerRealScan();
            
        } catch (error) {
            status.textContent = '❌ Demo failed';
            console.error('Robot demo error:', error);
        } finally {
            this.isRunning = false;
            startBtn.disabled = false;
            startBtn.textContent = '🚀 Start Robot Scan';
        }
    }
    
    updateDetectedList() {
        const list = document.getElementById('detected-list');
        list.innerHTML = this.detectedItems.map(item => 
            `<span class="bg-accent/20 text-accent px-1 py-0.5 rounded text-xs">${item}</span>`
        ).join('');
    }
    
    async triggerRealScan() {
        try {
            // Create a mock scan result to update the real inventory
            const mockItems = this.detectedItems.map(item => ({
                item: item,
                quantity: Math.floor(Math.random() * 3) + 1,
                location: 'fridge'
            }));
            
            // Call the real API to update inventory using form data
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
                
                const status = document.getElementById('robot-status');
                status.textContent = '✅ Inventory updated!';
            } else {
                console.log('Mock scan failed, but demo complete');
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
        const detectedOverlay = document.getElementById('detected-overlay');
        const status = document.getElementById('robot-status');
        const items = document.querySelectorAll('.item-block');
        
        // Reset positions
        robot.style.transform = 'translateX(0)';
        fridgeDoor.style.transform = 'translateX(0)';
        fridgeInterior.classList.add('hidden');
        scanEffect.style.opacity = '0';
        detectedOverlay.classList.add('hidden');
        
        // Reset items
        items.forEach(item => item.classList.remove('detected'));
        
        // Reset state
        this.isRunning = false;
        this.currentStep = 0;
        this.detectedItems = [];
        status.textContent = 'Ready';
        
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
