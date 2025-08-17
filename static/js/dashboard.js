// Dashboard JavaScript for real-time updates and interactions

class BACnetDashboard {
    constructor() {
        this.socket = null;
        this.charts = {};
        this.deviceData = {};
        this.init();
    }

    init() {
        this.initSocket();
        this.initCharts();
        this.bindEvents();
        this.loadInitialData();
    }

    initSocket() {
        // Initialize Socket.IO connection
        this.socket = io();

        this.socket.on('connect', () => {
            console.log('Connected to BACnet server');
            this.showStatus('Connected to server', 'success');
        });

        this.socket.on('disconnect', () => {
            console.log('Disconnected from server');
            this.showStatus('Disconnected from server', 'warning');
        });

        this.socket.on('device_discovered', (data) => {
            this.handleDeviceDiscovered(data);
        });

        this.socket.on('object_value_updated', (data) => {
            this.handleObjectValueUpdate(data);
        });

        this.socket.on('discovery_started', (data) => {
            this.showStatus('Device discovery started...', 'info');
        });

        this.socket.on('error', (data) => {
            this.showStatus(data.message, 'danger');
        });
    }

    initCharts() {
        // Initialize Chart.js charts for real-time data visualization
        const chartConfigs = [
            {
                id: 'temperatureChart',
                type: 'line',
                label: 'Temperature (°C)',
                color: 'rgb(255, 99, 132)',
                maxDataPoints: 50
            },
            {
                id: 'humidityChart',
                type: 'line',
                label: 'Humidity (%)',
                color: 'rgb(54, 162, 235)',
                maxDataPoints: 50
            }
        ];

        chartConfigs.forEach(config => {
            const ctx = document.getElementById(config.id);
            if (ctx) {
                this.charts[config.id] = new Chart(ctx, {
                    type: config.type,
                    data: {
                        labels: [],
                        datasets: [{
                            label: config.label,
                            data: [],
                            borderColor: config.color,
                            backgroundColor: config.color + '33',
                            tension: 0.1,
                            fill: false
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            x: {
                                display: true,
                                title: {
                                    display: true,
                                    text: 'Time'
                                }
                            },
                            y: {
                                display: true,
                                title: {
                                    display: true,
                                    text: config.label
                                }
                            }
                        },
                        plugins: {
                            legend: {
                                display: true,
                                position: 'top'
                            },
                            tooltip: {
                                mode: 'index',
                                intersect: false
                            }
                        },
                        interaction: {
                            mode: 'nearest',
                            axis: 'x',
                            intersect: false
                        }
                    }
                });
            }
        });
    }

    bindEvents() {
        // Bind UI event handlers
        
        // Device discovery button
        const discoveryBtn = document.getElementById('startDiscovery');
        if (discoveryBtn) {
            discoveryBtn.addEventListener('click', () => {
                this.startDiscovery();
            });
        }

        // Refresh devices button
        const refreshBtn = document.getElementById('refreshDevices');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                this.refreshDevices();
            });
        }

        // Object value write buttons
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('write-value-btn')) {
                const objectId = e.target.dataset.objectId;
                const currentValue = e.target.dataset.currentValue;
                this.showWriteValueModal(objectId, currentValue);
            }
        });

        // Modal form submission
        const writeValueForm = document.getElementById('writeValueForm');
        if (writeValueForm) {
            writeValueForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.handleWriteValue();
            });
        }
    }

    loadInitialData() {
        // Load initial device and object data
        this.refreshDevices();
        this.refreshLogs();
    }

    async startDiscovery() {
        try {
            const response = await fetch('/api/discovery/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                }
            });

            const data = await response.json();
            if (data.success) {
                this.showStatus('Device discovery started', 'success');
                // Refresh devices after a short delay
                setTimeout(() => this.refreshDevices(), 2000);
            } else {
                this.showStatus('Failed to start discovery', 'danger');
            }
        } catch (error) {
            console.error('Discovery error:', error);
            this.showStatus('Discovery request failed', 'danger');
        }
    }

    async refreshDevices() {
        try {
            const response = await fetch('/api/devices');
            const devices = await response.json();

            this.updateDevicesList(devices);
            this.updateDeviceCards(devices);

            // Update statistics
            this.updateStatistics(devices);

        } catch (error) {
            console.error('Failed to refresh devices:', error);
            this.showStatus('Failed to refresh devices', 'danger');
        }
    }

    updateDevicesList(devices) {
        const devicesList = document.getElementById('devicesList');
        if (!devicesList) return;

        devicesList.innerHTML = '';

        devices.forEach(device => {
            const deviceElement = this.createDeviceListItem(device);
            devicesList.appendChild(deviceElement);
        });
    }

    createDeviceListItem(device) {
        const listItem = document.createElement('div');
        listItem.className = 'list-group-item d-flex justify-content-between align-items-center';
        
        const statusBadge = device.is_online 
            ? '<span class="badge bg-success">Online</span>'
            : '<span class="badge bg-secondary">Offline</span>';

        listItem.innerHTML = `
            <div>
                <h6 class="mb-1">${device.name}</h6>
                <small class="text-muted">${device.ip_address} (ID: ${device.device_id})</small>
            </div>
            <div class="d-flex align-items-center">
                <span class="badge bg-info me-2">${device.object_count} objects</span>
                ${statusBadge}
            </div>
        `;

        listItem.addEventListener('click', () => {
            this.showDeviceDetails(device.id);
        });

        return listItem;
    }

    updateDeviceCards(devices) {
        const devicesGrid = document.getElementById('devicesGrid');
        if (!devicesGrid) return;

        devicesGrid.innerHTML = '';

        devices.forEach(device => {
            const cardElement = this.createDeviceCard(device);
            devicesGrid.appendChild(cardElement);
        });
    }

    createDeviceCard(device) {
        const card = document.createElement('div');
        card.className = 'col-md-6 col-lg-4 mb-4';

        const statusClass = device.is_online ? 'success' : 'secondary';
        const statusText = device.is_online ? 'Online' : 'Offline';

        card.innerHTML = `
            <div class="card h-100">
                <div class="card-header d-flex justify-content-between align-items-center">
                    <h6 class="card-title mb-0">${device.name}</h6>
                    <span class="badge bg-${statusClass}">${statusText}</span>
                </div>
                <div class="card-body">
                    <p class="card-text">
                        <small class="text-muted">
                            <i class="fas fa-network-wired"></i> ${device.ip_address}<br>
                            <i class="fas fa-building"></i> ${device.vendor_name || 'Unknown'}<br>
                            <i class="fas fa-microchip"></i> ${device.model_name || 'Unknown'}<br>
                            <i class="fas fa-cubes"></i> ${device.object_count} objects
                        </small>
                    </p>
                </div>
                <div class="card-footer">
                    <button class="btn btn-primary btn-sm" onclick="dashboard.showDeviceDetails(${device.id})">
                        <i class="fas fa-eye"></i> View Details
                    </button>
                    <button class="btn btn-outline-secondary btn-sm" onclick="dashboard.subscribeToDevice(${device.device_id})">
                        <i class="fas fa-bell"></i> Subscribe
                    </button>
                </div>
            </div>
        `;

        return card;
    }

    async showDeviceDetails(deviceId) {
        try {
            // Load device objects
            const response = await fetch(`/api/devices/${deviceId}/objects`);
            const objects = await response.json();

            this.displayDeviceObjectsModal(objects);

        } catch (error) {
            console.error('Failed to load device details:', error);
            this.showStatus('Failed to load device details', 'danger');
        }
    }

    displayDeviceObjectsModal(objects) {
        const modalBody = document.getElementById('deviceObjectsModalBody');
        if (!modalBody) return;

        modalBody.innerHTML = '';

        if (objects.length === 0) {
            modalBody.innerHTML = '<p class="text-muted">No objects found for this device.</p>';
            return;
        }

        const table = document.createElement('table');
        table.className = 'table table-striped';
        
        table.innerHTML = `
            <thead>
                <tr>
                    <th>Object Type</th>
                    <th>Instance</th>
                    <th>Name</th>
                    <th>Value</th>
                    <th>Units</th>
                    <th>Actions</th>
                </tr>
            </thead>
            <tbody></tbody>
        `;

        const tbody = table.querySelector('tbody');

        objects.forEach(obj => {
            const row = document.createElement('tr');
            
            const objectTypeIcon = this.getObjectTypeIcon(obj.object_type);
            
            row.innerHTML = `
                <td>
                    <i class="${objectTypeIcon}"></i>
                    ${obj.object_type}
                </td>
                <td>${obj.object_instance}</td>
                <td>${obj.object_name || 'N/A'}</td>
                <td class="object-value" data-object-id="${obj.id}">
                    <span class="value">${obj.present_value || 'N/A'}</span>
                    <small class="text-muted d-block">
                        Updated: ${obj.last_updated ? new Date(obj.last_updated).toLocaleString() : 'Never'}
                    </small>
                </td>
                <td>${obj.units || 'N/A'}</td>
                <td>
                    <button class="btn btn-sm btn-outline-primary write-value-btn" 
                            data-object-id="${obj.id}" 
                            data-current-value="${obj.present_value || ''}">
                        <i class="fas fa-edit"></i> Write
                    </button>
                </td>
            `;

            tbody.appendChild(row);
        });

        modalBody.appendChild(table);

        // Show the modal
        const modal = new bootstrap.Modal(document.getElementById('deviceObjectsModal'));
        modal.show();
    }

    getObjectTypeIcon(objectType) {
        const icons = {
            'analogInput': 'fas fa-thermometer-half',
            'analogOutput': 'fas fa-sliders-h',
            'binaryInput': 'fas fa-toggle-off',
            'binaryOutput': 'fas fa-toggle-on',
            'multiStateInput': 'fas fa-list-ol',
            'multiStateOutput': 'fas fa-list-ol'
        };

        return icons[objectType] || 'fas fa-cube';
    }

    showWriteValueModal(objectId, currentValue) {
        const modal = new bootstrap.Modal(document.getElementById('writeValueModal'));
        
        document.getElementById('writeObjectId').value = objectId;
        document.getElementById('newValue').value = currentValue;
        
        modal.show();
    }

    async handleWriteValue() {
        const objectId = document.getElementById('writeObjectId').value;
        const newValue = document.getElementById('newValue').value;

        if (!newValue.trim()) {
            this.showStatus('Please enter a value', 'warning');
            return;
        }

        try {
            const response = await fetch(`/api/objects/${objectId}/write`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ value: newValue })
            });

            const data = await response.json();

            if (data.success) {
                this.showStatus('Value written successfully', 'success');
                
                // Close modal
                const modal = bootstrap.Modal.getInstance(document.getElementById('writeValueModal'));
                modal.hide();
                
                // Update the displayed value
                this.updateObjectValueDisplay(objectId, newValue);
                
            } else {
                this.showStatus(data.error || 'Failed to write value', 'danger');
            }

        } catch (error) {
            console.error('Write value error:', error);
            this.showStatus('Failed to write value', 'danger');
        }
    }

    updateObjectValueDisplay(objectId, newValue) {
        const valueElement = document.querySelector(`[data-object-id="${objectId}"] .value`);
        if (valueElement) {
            valueElement.textContent = newValue;
            valueElement.parentElement.classList.add('text-success');
            setTimeout(() => {
                valueElement.parentElement.classList.remove('text-success');
            }, 2000);
        }
    }

    handleDeviceDiscovered(data) {
        console.log('Device discovered:', data);
        this.showStatus(`Device discovered: ${data.name} (${data.ip_address})`, 'success');
        
        // Refresh device list if this is a new device
        if (data.is_new) {
            setTimeout(() => this.refreshDevices(), 1000);
        }
    }

    handleObjectValueUpdate(data) {
        console.log('Object value updated:', data);
        
        // Update real-time charts if this is a monitored object
        this.updateCharts(data);
        
        // Update displayed values in tables/cards
        this.updateObjectValueDisplay(data.object_id, data.new_value);
        
        // Show notification for significant changes
        if (data.operation === 'write') {
            this.showStatus(`${data.object_name}: ${data.old_value} → ${data.new_value}`, 'info');
        }
    }

    updateCharts(data) {
        // Update charts with new data points
        if (data.object_type === 'analogInput' && data.object_name.toLowerCase().includes('temperature')) {
            this.addDataToChart('temperatureChart', data.new_value, new Date(data.timestamp));
        } else if (data.object_type === 'analogInput' && data.object_name.toLowerCase().includes('humidity')) {
            this.addDataToChart('humidityChart', data.new_value, new Date(data.timestamp));
        }
    }

    addDataToChart(chartId, value, timestamp) {
        const chart = this.charts[chartId];
        if (!chart) return;

        const timeLabel = timestamp.toLocaleTimeString();
        const numericValue = parseFloat(value) || 0;

        chart.data.labels.push(timeLabel);
        chart.data.datasets[0].data.push(numericValue);

        // Keep only the latest data points
        const maxPoints = 50;
        if (chart.data.labels.length > maxPoints) {
            chart.data.labels.shift();
            chart.data.datasets[0].data.shift();
        }

        chart.update('none'); // Update without animation for better performance
    }

    subscribeToDevice(deviceId) {
        if (this.socket) {
            this.socket.emit('subscribe_device', { device_id: deviceId });
            this.showStatus(`Subscribed to device updates for ID: ${deviceId}`, 'info');
        }
    }

    async refreshLogs() {
        try {
            const response = await fetch('/api/logs?per_page=20');
            const data = await response.json();

            this.updateLogsTable(data.logs);

        } catch (error) {
            console.error('Failed to refresh logs:', error);
        }
    }

    updateLogsTable(logs) {
        const logsTable = document.getElementById('logsTableBody');
        if (!logsTable) return;

        logsTable.innerHTML = '';

        logs.forEach(log => {
            const row = document.createElement('tr');
            
            const statusIcon = log.success 
                ? '<i class="fas fa-check-circle text-success"></i>'
                : '<i class="fas fa-exclamation-triangle text-danger"></i>';

            const operationBadge = this.getOperationBadge(log.operation);

            row.innerHTML = `
                <td>${new Date(log.timestamp).toLocaleString()}</td>
                <td>${log.device_name}</td>
                <td>${log.object_name}</td>
                <td>${operationBadge}</td>
                <td>${log.old_value || 'N/A'}</td>
                <td>${log.new_value || 'N/A'}</td>
                <td>${statusIcon}</td>
            `;

            if (!log.success && log.error_message) {
                row.title = log.error_message;
                row.classList.add('table-danger');
            }

            logsTable.appendChild(row);
        });
    }

    getOperationBadge(operation) {
        const badges = {
            'read': '<span class="badge bg-info">Read</span>',
            'write': '<span class="badge bg-warning">Write</span>',
            'discovery': '<span class="badge bg-success">Discovery</span>'
        };

        return badges[operation] || `<span class="badge bg-secondary">${operation}</span>`;
    }

    updateStatistics(devices) {
        const totalDevices = devices.length;
        const onlineDevices = devices.filter(d => d.is_online).length;
        const totalObjects = devices.reduce((sum, d) => sum + d.object_count, 0);

        // Update statistics cards
        const totalDevicesElement = document.getElementById('totalDevices');
        if (totalDevicesElement) totalDevicesElement.textContent = totalDevices;

        const onlineDevicesElement = document.getElementById('onlineDevices');
        if (onlineDevicesElement) onlineDevicesElement.textContent = onlineDevices;

        const totalObjectsElement = document.getElementById('totalObjects');
        if (totalObjectsElement) totalObjectsElement.textContent = totalObjects;
    }

    showStatus(message, type = 'info') {
        // Create and show toast notification
        const toastContainer = document.getElementById('toastContainer');
        if (!toastContainer) return;

        const toastId = 'toast-' + Date.now();
        const toast = document.createElement('div');
        toast.id = toastId;
        toast.className = `toast align-items-center text-white bg-${type} border-0`;
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');
        toast.setAttribute('aria-atomic', 'true');

        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;

        toastContainer.appendChild(toast);

        const bsToast = new bootstrap.Toast(toast);
        bsToast.show();

        // Remove toast element after it's hidden
        toast.addEventListener('hidden.bs.toast', () => {
            toastContainer.removeChild(toast);
        });
    }
}

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.dashboard = new BACnetDashboard();
});
