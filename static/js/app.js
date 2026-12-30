/* ==========================================================================
   GENESIS QUANTUM - Web3 3D Wallet Dashboard JavaScript Engine
   ========================================================================== */

document.addEventListener('DOMContentLoaded', () => {

    // Global State
    const state = {
        rpcUrl: '',
        chainId: null,
        accountAddress: '',
        txRevision: 0,
        stashedTxPayload: null,
        signedRawTxHex: null,
        particleCount: 2000,
        rotationSpeed: 0.005,
        themeColor: 0x00f3ff,
        activeGeometry: 'ico'
    };

    // 3D Engine Variables (Declared at top of scope to prevent TDZ errors)
    let scene, camera, renderer, quantumCore, particleSystem, pointLight, coreMaterial;
    let mouseX = 0, mouseY = 0;
    let targetRotationX = 0, targetRotationY = 0;

    // Initialize 3D Visual Engine & Web3 Dashboard Modules
    init3DEngine();
    initSidebarNav();
    initCopyButtons();
    initModalEvents();
    initDashboardEvents();

    // Initial Data Fetch
    loadSystemStatus();
    loadWallet();
    loadTransactionHistory();


    /* ==========================================================================
       1. REUSABLE API REQUEST WRAPPER
       ========================================================================== */
    async function apiRequest(url, method = 'GET', body = null) {
        try {
            const options = {
                method: method,
                headers: { 'Content-Type': 'application/json' }
            };
            if (method === 'POST') options.body = JSON.stringify(body || {});

            const response = await fetch(url, options);
            const data = await response.json();

            if (!response.ok && !data.error) {
                data.error = `HTTP Error ${response.status}: ${response.statusText}`;
            }

            return data;
        } catch (err) {
            return { success: false, error: err.message || 'Network request failed' };
        }
    }


    /* ==========================================================================
       2. THREE.JS 3D WEBGL ENGINE
       ========================================================================== */
    function init3DEngine() {
        const container = document.getElementById('canvas-container');
        if (!container || typeof THREE === 'undefined') return;

        const THREE_LIB = window.THREE;

        scene = new THREE_LIB.Scene();
        scene.fog = new THREE_LIB.FogExp2(0x050814, 0.015);

        camera = new THREE_LIB.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 0.1, 1000);
        camera.position.z = 25;

        renderer = new THREE_LIB.WebGLRenderer({ antialias: true, alpha: true });
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        container.appendChild(renderer.domElement);

        createQuantumCore(THREE_LIB, state.activeGeometry);
        createParticleField(THREE_LIB, state.particleCount);

        const ambientLight = new THREE_LIB.AmbientLight(0xffffff, 0.4);
        scene.add(ambientLight);

        pointLight = new THREE_LIB.PointLight(state.themeColor, 3, 50);
        pointLight.position.set(0, 0, 10);
        scene.add(pointLight);

        window.addEventListener('resize', onWindowResize);
        document.addEventListener('mousemove', onMouseMove);

        animate3D();
    }

    function createQuantumCore(THREE_LIB, geomType) {
        if (quantumCore) scene.remove(quantumCore);

        let geometry;
        if (geomType === 'torus') {
            geometry = new THREE_LIB.TorusKnotGeometry(4.5, 1.2, 128, 32);
        } else if (geomType === 'octa') {
            geometry = new THREE_LIB.OctahedronGeometry(6, 2);
        } else {
            geometry = new THREE_LIB.IcosahedronGeometry(6, 2);
        }

        coreMaterial = new THREE_LIB.MeshStandardMaterial({
            color: state.themeColor,
            wireframe: true,
            emissive: state.themeColor,
            emissiveIntensity: 0.5,
            roughness: 0.2,
            metalness: 0.8
        });

        quantumCore = new THREE_LIB.Mesh(geometry, coreMaterial);
        scene.add(quantumCore);
    }

    function createParticleField(THREE_LIB, count) {
        if (particleSystem) scene.remove(particleSystem);

        const geometry = new THREE_LIB.BufferGeometry();
        const positions = new Float32Array(count * 3);
        const colors = new Float32Array(count * 3);
        const baseColor = new THREE_LIB.Color(state.themeColor);

        for (let i = 0; i < count * 3; i += 3) {
            positions[i] = (Math.random() - 0.5) * 80;
            positions[i + 1] = (Math.random() - 0.5) * 80;
            positions[i + 2] = (Math.random() - 0.5) * 80;

            colors[i] = baseColor.r * (0.5 + Math.random() * 0.5);
            colors[i + 1] = baseColor.g * (0.5 + Math.random() * 0.5);
            colors[i + 2] = baseColor.b * (0.5 + Math.random() * 0.5);
        }

        geometry.setAttribute('position', new THREE_LIB.BufferAttribute(positions, 3));
        geometry.setAttribute('color', new THREE_LIB.BufferAttribute(colors, 3));

        const material = new THREE_LIB.PointsMaterial({
            size: 0.2,
            vertexColors: true,
            transparent: true,
            opacity: 0.8
        });

        particleSystem = new THREE_LIB.Points(geometry, material);
        scene.add(particleSystem);
    }

    function animate3D() {
        requestAnimationFrame(animate3D);

        if (quantumCore) {
            quantumCore.rotation.x += state.rotationSpeed;
            quantumCore.rotation.y += state.rotationSpeed * 1.5;
        }

        if (particleSystem) {
            particleSystem.rotation.y -= state.rotationSpeed * 0.5;
        }

        targetRotationY += (mouseX - targetRotationY) * 0.05;
        targetRotationX += (mouseY - targetRotationX) * 0.05;

        if (camera) {
            camera.position.x = targetRotationY * 5;
            camera.position.y = -targetRotationX * 5;
            camera.lookAt(scene.position);
        }

        if (renderer && scene && camera) {
            renderer.render(scene, camera);
        }
    }

    function onMouseMove(event) {
        mouseX = (event.clientX / window.innerWidth) * 2 - 1;
        mouseY = -(event.clientY / window.innerHeight) * 2 + 1;

        if (pointLight) {
            pointLight.position.x = mouseX * 15;
            pointLight.position.y = mouseY * 15;
        }
    }

    function onWindowResize() {
        if (!camera || !renderer) return;
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
    }

    function triggerQuantumPulse() {
        if (!coreMaterial || !pointLight) return;
        const oldIntensity = pointLight.intensity;
        pointLight.intensity = 10;
        coreMaterial.emissiveIntensity = 2.0;

        setTimeout(() => {
            pointLight.intensity = oldIntensity;
            coreMaterial.emissiveIntensity = 0.5;
        }, 600);
    }


    /* ==========================================================================
       3. NAVIGATION & TAB SWITCHING
       ========================================================================== */
    function initSidebarNav() {
        const navItems = document.querySelectorAll('.nav-item');
        const tabPanes = document.querySelectorAll('.tab-pane');
        const pageTitle = document.getElementById('page-title');

        navItems.forEach(item => {
            item.addEventListener('click', () => {
                const targetTab = item.getAttribute('data-tab');

                navItems.forEach(i => i.classList.remove('active'));
                tabPanes.forEach(p => p.classList.remove('active'));

                item.classList.add('active');
                const targetPane = document.getElementById(targetTab);
                if (targetPane) targetPane.classList.add('active');

                if (pageTitle) {
                    pageTitle.innerText = item.innerText.trim().toUpperCase();
                }
            });
        });

        window.switchToTab = function(tabId) {
            const btn = document.querySelector(`.nav-item[data-tab="${tabId}"]`);
            if (btn) btn.click();
        };
    }


    /* ==========================================================================
       4. COPY TO CLIPBOARD HELPER
       ========================================================================== */
    function initCopyButtons() {
        window.copyToClipboard = function(elementId) {
            const input = document.getElementById(elementId);
            if (!input || !input.value) return;

            navigator.clipboard.writeText(input.value).then(() => {
                showToast('Copied to Clipboard!', 'success');
            }).catch(err => {
                showToast('Failed to copy: ' + err, 'error');
            });
        };

        window.copyText = function(elementId) {
            const elem = document.getElementById(elementId);
            if (!elem) return;
            navigator.clipboard.writeText(elem.innerText).then(() => {
                showToast('Payload Copied!', 'success');
            });
        };
    }


    /* ==========================================================================
       5. MODAL WORKFLOW HANDLERS & TRANSACTION EXECUTION
       ========================================================================== */
    function initModalEvents() {
        const modal = document.getElementById('confirm-tx-modal');
        const openBtn = document.getElementById('btn-open-confirm-modal');
        const closeBtn = document.getElementById('btn-close-modal');
        const cancelBtn = document.getElementById('btn-cancel-tx');
        const confirmBroadcastBtn = document.getElementById('btn-confirm-broadcast');
        for (const input of document.querySelectorAll('#tx-to-address, #tx-value-eth, input[name="tx-type"]')) {
            input.addEventListener('input', () => {
                state.txRevision++;
                state.stashedTxPayload = null;
                state.signedRawTxHex = null;
                document.getElementById('btn-sign-tx').disabled = true;
                document.getElementById('tx-payload-json').textContent = 'Build a new payload.';
                modal.classList.remove('active');
            });
        }

        if (openBtn) {
            openBtn.addEventListener('click', async () => {
                const toAddr = document.getElementById('tx-to-address').value.trim();
                const valEth = document.getElementById('tx-value-eth').value.trim();
                const isEip1559 = document.querySelector('input[name="tx-type"]:checked').value === 'eip1559';

                if (!toAddr) {
                    showToast('Please enter recipient address.', 'error');
                    return;
                }

                // If payload is not created yet, create it now!
                if (!state.stashedTxPayload) {
                    openBtn.disabled = true;
                    openBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> BUILDING PAYLOAD...';

                    const revision = state.txRevision;
                    const res = await apiRequest('/api/transaction/create', 'POST', {
                        to_address: toAddr,
                        value_in_ether: valEth,
                        is_eip1559: isEip1559
                    });

                    openBtn.disabled = false;
                    openBtn.innerHTML = '<i class="fa-solid fa-tower-broadcast"></i> SIGN & BROADCAST TRANSACTION';

                    if (revision !== state.txRevision) return;
                    if (res.success && res.transaction) {
                        state.signedRawTxHex = null;
                        state.stashedTxPayload = res.transaction;
                        document.getElementById('tx-payload-json').innerText = JSON.stringify(res.transaction, null, 2);
                        document.getElementById('btn-sign-tx').disabled = false;
                    } else {
                        showToast('Error building transaction: ' + res.error, 'error');
                        return;
                    }
                }

                const dest = state.stashedTxPayload.to || toAddr;
                const valWei = state.stashedTxPayload.value || 0;
                const wei = BigInt(valWei);
                const fraction = (wei % 1000000000000000000n).toString().padStart(18, '0').replace(/0+$/, '');
                const displayEth = (wei / 1000000000000000000n).toString() + (fraction ? '.' + fraction : '');

                document.getElementById('modal-from').innerText = state.accountAddress;
                document.getElementById('modal-to').innerText = dest;
                document.getElementById('modal-amount').innerText = displayEth + ' ETH';

                modal.classList.add('active');
            });
        }

        if (closeBtn) closeBtn.addEventListener('click', () => modal.classList.remove('active'));
        if (cancelBtn) cancelBtn.addEventListener('click', () => modal.classList.remove('active'));

        if (confirmBroadcastBtn) {
            confirmBroadcastBtn.addEventListener('click', async () => {
                modal.classList.remove('active');
                await broadcastTransaction();
            });
        }
    }


    /* ==========================================================================
       6. WEB3 DASHBOARD CORE LOGIC & API CALLS
       ========================================================================== */
    function initDashboardEvents() {

        // Global Refresh Button
        const refreshBtn = document.getElementById('btn-global-refresh');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                loadSystemStatus();
                loadWallet();
                loadTransactionHistory();
                triggerQuantumPulse();
                showToast('Dashboard Data Refreshed!', 'info');
            });
        }

        // Test Connection Button
        const testConnBtn = document.getElementById('btn-test-connection');
        if (testConnBtn) {
            testConnBtn.addEventListener('click', async () => {
                testConnBtn.disabled = true;
                const res = await apiRequest('/api/connection/test', 'POST');
                testConnBtn.disabled = false;

                if (res.success && res.connected) {
                    showToast(`RPC Connected! Block #${res.latest_block} (${res.gas_price_gwei} Gwei)`, 'success');
                } else {
                    showToast('RPC Disconnected: ' + (res.error || 'Check RPC configuration'), 'error');
                }
                triggerQuantumPulse();
            });
        }

        // Generate Wallet Button
        const genBtn = document.getElementById('btn-generate-wallet');
        if (genBtn) {
            genBtn.addEventListener('click', async () => {
                const signInit = document.getElementById('gen-sign-init').checked;
                genBtn.disabled = true;
                genBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> GENERATING...';

                const res = await apiRequest('/api/wallet/generate', 'POST', { sign_init: signInit });
                genBtn.disabled = false;
                genBtn.innerHTML = '<i class="fa-solid fa-arrows-rotate"></i> GENERATE NEW ETHEREUM WALLET';

                if (res.success && res.data) {
                    document.getElementById('gen-output-address').value = res.data.address;
                    document.getElementById('gen-output-pk').value = res.data.private_key;

                    if (res.data.signed_message) {
                        document.getElementById('gen-sig-group').style.display = 'block';
                        document.getElementById('gen-output-sig').value = res.data.signed_message.signature;
                    } else {
                        document.getElementById('gen-sig-group').style.display = 'none';
                    }

                    showToast('New Ethereum Wallet Generated!', 'success');
                    triggerQuantumPulse();
                } else {
                    showToast('Wallet Generation Error: ' + res.error, 'error');
                }
            });
        }

        // Address Explorer Balance Query
        const exploreBtn = document.getElementById('btn-explore-address');
        if (exploreBtn) {
            exploreBtn.addEventListener('click', async () => {
                const addr = document.getElementById('explorer-address-input').value.trim();
                if (!addr) {
                    showToast('Please enter an address.', 'error');
                    return;
                }

                exploreBtn.disabled = true;
                exploreBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> QUERYING...';

                const res = await apiRequest('/api/address/balance', 'POST', { address: addr });
                exploreBtn.disabled = false;
                exploreBtn.innerHTML = '<i class="fa-solid fa-search"></i> CHECK BALANCE';

                if (res.success) {
                    document.getElementById('res-address').innerText = res.address;
                    document.getElementById('res-bal-eth').innerText = res.balance_eth.toFixed(6) + ' ETH';
                    document.getElementById('res-bal-wei').innerText = res.balance_wei + ' WEI';
                    document.getElementById('res-network').innerText = res.network + ' (Success)';

                    document.getElementById('explorer-results').style.display = 'block';
                    showToast('Address Balance Query Complete!', 'success');
                    triggerQuantumPulse();
                } else {
                    showToast('Query Error: ' + res.error, 'error');
                }
            });
        }

        // Estimate Gas Button
        const estGasBtn = document.getElementById('btn-estimate-gas');
        if (estGasBtn) {
            estGasBtn.addEventListener('click', async () => {
                const toAddr = document.getElementById('tx-to-address').value.trim();
                const valEth = document.getElementById('tx-value-eth').value.trim();

                if (!toAddr) {
                    showToast('Enter recipient address.', 'error');
                    return;
                }

                estGasBtn.disabled = true;
                const res = await apiRequest('/api/transaction/estimate-gas', 'POST', {
                    to_address: toAddr,
                    value_in_ether: valEth
                });
                estGasBtn.disabled = false;

                if (res.success) {
                    document.getElementById('est-gas-units').innerText = res.estimated_gas.toLocaleString();
                    document.getElementById('est-gas-gwei').innerText = res.gas_price_gwei + ' Gwei';
                    document.getElementById('est-gas-eth').innerText = res.estimated_fee_eth.toFixed(6) + ' ETH';
                    document.getElementById('gas-estimate-box').style.display = 'flex';

                    setWizardStep(2);
                    showToast('Gas Estimation Complete!', 'success');
                } else {
                    showToast('Gas Estimate Error: ' + res.error, 'error');
                }
            });
        }

        // Build Transaction Payload Button
        const buildTxBtn = document.getElementById('btn-build-tx');
        if (buildTxBtn) {
            buildTxBtn.addEventListener('click', async () => {
                const toAddr = document.getElementById('tx-to-address').value.trim();
                const valEth = document.getElementById('tx-value-eth').value.trim();
                const isEip1559 = document.querySelector('input[name="tx-type"]:checked').value === 'eip1559';

                if (!toAddr) {
                    showToast('Recipient address is required.', 'error');
                    return;
                }

                buildTxBtn.disabled = true;
                const revision = ++state.txRevision;
                state.stashedTxPayload = null;
                state.signedRawTxHex = null;
                const res = await apiRequest('/api/transaction/create', 'POST', {
                    to_address: toAddr,
                    value_in_ether: valEth,
                    is_eip1559: isEip1559
                });
                buildTxBtn.disabled = false;
                if (revision !== state.txRevision) return;

                if (res.success && res.transaction) {
                    state.signedRawTxHex = null;
                        state.stashedTxPayload = res.transaction;
                    document.getElementById('tx-payload-json').innerText = JSON.stringify(res.transaction, null, 2);

                    document.getElementById('btn-sign-tx').disabled = false;
                    document.getElementById('btn-open-confirm-modal').disabled = false;

                    setWizardStep(2);
                    showToast('Transaction Payload Created!', 'success');
                    triggerQuantumPulse();
                } else {
                    showToast('Payload Creation Error: ' + res.error, 'error');
                }
            });
        }

        // Sign Transaction Button
        const signTxBtn = document.getElementById('btn-sign-tx');
        if (signTxBtn) {
            signTxBtn.addEventListener('click', async () => {
                if (!state.stashedTxPayload) return;

                signTxBtn.disabled = true;
                const revision = state.txRevision;
                const res = await apiRequest('/api/transaction/sign', 'POST', {
                    transaction: state.stashedTxPayload
                });
                signTxBtn.disabled = false;
                if (revision !== state.txRevision) return;

                if (res.success && res.raw_transaction) {
                    state.signedRawTxHex = res.raw_transaction;
                    showToast('Transaction Payload Signed!', 'success');
                    setWizardStep(3);
                    triggerQuantumPulse();
                } else {
                    showToast('Signing Error: ' + res.error, 'error');
                }
            });
        }

        // Check Receipt Button
        const checkRecBtn = document.getElementById('btn-check-receipt');
        if (checkRecBtn) {
            checkRecBtn.addEventListener('click', async () => {
                const txHash = document.getElementById('receipt-hash-input').value.trim();
                if (!txHash) {
                    showToast('Transaction hash required.', 'error');
                    return;
                }

                checkRecBtn.disabled = true;
                const res = await apiRequest(`/api/transaction/receipt/${txHash}`);
                checkRecBtn.disabled = false;

                if (res.success && res.receipt) {
                    const rec = res.receipt;
                    document.getElementById('rec-status').innerText = rec.status;
                    document.getElementById('rec-block').innerText = '#' + rec.block_number;
                    document.getElementById('rec-gas').innerText = rec.gas_used.toLocaleString();
                    document.getElementById('rec-fee').innerText = rec.total_fee_eth.toFixed(6) + ' ETH';

                    document.getElementById('receipt-results').style.display = 'block';
                    showToast('Receipt Status: ' + rec.status, 'success');
                    triggerQuantumPulse();
                } else {
                    showToast('Receipt Fetch Error: ' + (res.error || 'Pending confirmation'), 'error');
                }
            });
        }

        // 3D Visual Customizers
        const rotSpeedInput = document.getElementById('ctrl-rot-speed');
        if (rotSpeedInput) {
            rotSpeedInput.addEventListener('input', (e) => state.rotationSpeed = parseFloat(e.target.value));
        }

        const geomSelect = document.getElementById('ctrl-geom-select');
        if (geomSelect) {
            geomSelect.addEventListener('change', (e) => {
                state.activeGeometry = e.target.value;
                if (window.THREE) createQuantumCore(window.THREE, state.activeGeometry);
            });
        }
    }


    /* ==========================================================================
       7. DATA LOADERS & BROADCAST PROCESSOR
       ========================================================================== */
    async function loadSystemStatus() {
        const res = await apiRequest('/api/status');
        if (res.success) {
            state.rpcUrl = res.rpc_url;
            state.chainId = res.chain_id;
            state.accountAddress = res.current_account;

            document.getElementById('dash-network-name').innerText = res.network_name;
            document.getElementById('dash-rpc-endpoint').innerText = res.rpc_url;
            document.getElementById('dash-conn-status').innerText = res.connected ? 'Connected' : 'Disconnected';
            document.getElementById('dash-chain-id-sub').innerText = 'Chain ID: ' + res.chain_id;
            document.getElementById('dash-latest-block').innerText = '#' + (res.latest_block || '--');

            document.getElementById('header-chain-id').innerText = 'Chain #' + res.chain_id;
            document.getElementById('header-latest-block').innerText = 'Block #' + (res.latest_block || '--');
            document.getElementById('sidebar-net-text').innerText = (res.connected ? 'Connected' : 'Disconnected');

            document.getElementById('net-rpc-url').innerText = res.rpc_url;
            document.getElementById('net-chain-id').innerText = res.chain_id;
            document.getElementById('net-block-num').innerText = '#' + (res.latest_block || '--');
            document.getElementById('net-status-text').innerText = res.connected ? 'Connected' : 'Disconnected';

            document.getElementById('dash-address-input').value = res.current_account;
            document.getElementById('tx-from-address').value = res.current_account;

            const timeStr = new Date().toLocaleTimeString();
            document.getElementById('last-updated-text').innerText = 'Last Updated: ' + timeStr;
        }
    }

    async function loadWallet() {
        const res = await apiRequest('/api/wallet');
        if (res.success && res.data) {
            const w = res.data;
            document.getElementById('dash-bal-eth').innerText = w.balance_eth.toFixed(6);
            document.getElementById('dash-bal-wei').innerText = w.balance_wei + ' WEI';

            document.getElementById('wallet-address').value = w.address;
            document.getElementById('wallet-bal-eth').innerText = w.balance_eth.toFixed(6) + ' ETH';
            document.getElementById('wallet-network').innerText = w.network;
        }
    }

    async function broadcastTransaction() {
        if (!state.stashedTxPayload) {
            showToast('Build and confirm a fresh transaction first.', 'error');
            return;
        }
        const toAddr = document.getElementById('tx-to-address').value.trim();
        const valEth = document.getElementById('tx-value-eth').value.trim();
        const isEip1559 = document.querySelector('input[name="tx-type"]:checked').value === 'eip1559';

        setWizardStep(4);
        showToast('Broadcasting transaction to network...', 'info');

        const payload = {
            transaction: state.stashedTxPayload,
            signed_raw_transaction: state.signedRawTxHex,
            to_address: toAddr,
            value_in_ether: valEth,
            is_eip1559: isEip1559
        };

        const res = await apiRequest('/api/transaction/send', 'POST', payload);

        if (res.success && res.tx_hash) {
            state.txRevision++;
            state.stashedTxPayload = null;
            state.signedRawTxHex = null;
            document.getElementById('btn-sign-tx').disabled = true;
            setWizardStep(5);
            showToast('Tx Broadcasted Successfully! Hash: ' + res.tx_hash.substring(0, 16) + '...', 'success');
            
            document.getElementById('receipt-hash-input').value = res.tx_hash;
            
            // Reload transaction history & balance
            loadTransactionHistory();
            loadWallet();
            triggerQuantumPulse();
        } else {
            showToast('Transfer Failed: ' + (res.error || 'Check balance and parameters'), 'error');
        }
    }

    function escapeHtml(value) {
        return String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[ch]));
    }

    async function loadTransactionHistory() {
        const res = await apiRequest('/api/transactions');
        const tbody = document.getElementById('tx-history-tbody');
        const recentList = document.getElementById('dash-recent-list');
        if (!tbody || !res.success) return;

        const txs = res.transactions || [];

        if (txs.length === 0) {
            tbody.innerHTML = '<tr><td colspan="8" class="text-center">No transaction history found.</td></tr>';
            if (recentList) recentList.innerHTML = '<div class="empty-state">No recent activity.</div>';
            return;
        }

        let html = '';
        txs.forEach((tx, idx) => {
            const hashShort = tx.tx_hash ? `${tx.tx_hash.substring(0, 8)}...${tx.tx_hash.substring(tx.tx_hash.length - 6)}` : '--';
            const fromShort = tx.from ? `${tx.from.substring(0, 6)}...` : '--';
            const toShort = tx.to ? `${tx.to.substring(0, 6)}...` : '--';
            const statusClass = tx.status.includes('SUCCESS') ? 'success' : 'pending';

            html += `
                <tr>
                    <td>${escapeHtml(tx.id || idx + 1)}</td>
                    <td>${escapeHtml(tx.timestamp || '--')}</td>
                    <td><span class="glow-cyan">${escapeHtml(hashShort)}</span></td>
                    <td>${escapeHtml(fromShort)}</td>
                    <td>${escapeHtml(toShort)}</td>
                    <td>${tx.amount_eth ? Number(tx.amount_eth).toFixed(6) : '0.000000'}</td>
                    <td><span class="status-badge-sm ${statusClass}">${escapeHtml(tx.status)}</span></td>
                    <td>
                        <a href="https://sepolia.etherscan.io/tx/${encodeURIComponent(tx.tx_hash || '')}" target="_blank" rel="noopener noreferrer" class="btn-text-link">
                            <i class="fa-solid fa-arrow-up-right-from-square"></i>
                        </a>
                    </td>
                </tr>
            `;
        });
        tbody.innerHTML = html;

        if (recentList) {
            let recHtml = '';
            txs.slice(0, 3).forEach(tx => {
                recHtml += `
                    <div class="info-item">
                        <div>
                            <div class="info-title">To: ${escapeHtml(tx.to ? tx.to.substring(0, 10) : '0x...')}...</div>
                            <small class="dash-card-sub">${escapeHtml(tx.timestamp)}</small>
                        </div>
                        <span class="info-val glow-cyan">${tx.amount_eth ? Number(tx.amount_eth).toFixed(4) : '0.0000'} ETH</span>
                    </div>
                `;
            });
            recentList.innerHTML = recHtml;
        }
    }

    function setWizardStep(stepNum) {
        for (let i = 1; i <= 5; i++) {
            const el = document.getElementById(`wiz-step-${i}`);
            if (el) {
                if (i <= stepNum) el.classList.add('active');
                else el.classList.remove('active');
            }
        }
    }


    /* ==========================================================================
       8. TOAST NOTIFICATIONS
       ========================================================================== */
    function showToast(message, type = 'info') {
        const container = document.getElementById('toast-container');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `
            <i class="fa-solid ${type === 'error' ? 'fa-triangle-exclamation' : 'fa-circle-check'}"></i>
            <span></span>
        `;

        toast.querySelector('span').textContent = message;
        container.appendChild(toast);

        setTimeout(() => {
            toast.style.opacity = '0';
            toast.style.transform = 'translateX(100%)';
            setTimeout(() => toast.remove(), 300);
        }, 3500);
    }

});
