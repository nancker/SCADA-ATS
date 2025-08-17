from flask import render_template, request, jsonify, redirect, url_for, flash
from flask_socketio import emit
from datetime import datetime, timedelta
import json
import logging

from app import app, db, socketio, bacnet_service
from models import BACnetDevice, BACnetObject, DeviceLog, NetworkConfig, PollingConfig

logger = logging.getLogger(__name__)

@app.route('/')
def index():
    """Dashboard home page"""
    # Get summary statistics
    total_devices = BACnetDevice.query.count()
    online_devices = BACnetDevice.query.filter_by(is_online=True).count()
    total_objects = BACnetObject.query.count()
    recent_logs = DeviceLog.query.order_by(DeviceLog.timestamp.desc()).limit(10).all()
    
    return render_template('index.html', 
                         total_devices=total_devices,
                         online_devices=online_devices,
                         total_objects=total_objects,
                         recent_logs=recent_logs)

@app.route('/devices')
def devices():
    """Device management page"""
    devices = BACnetDevice.query.all()
    return render_template('devices.html', devices=devices)

@app.route('/devices/<int:device_id>')
def device_detail(device_id):
    """Device detail page with objects"""
    device = BACnetDevice.query.get_or_404(device_id)
    objects = BACnetObject.query.filter_by(device_id=device_id).all()
    logs = DeviceLog.query.filter_by(device_id=device_id).order_by(DeviceLog.timestamp.desc()).limit(50).all()
    
    return render_template('device_detail.html', device=device, objects=objects, logs=logs)

@app.route('/dashboard')
def dashboard():
    """Real-time monitoring dashboard"""
    devices = BACnetDevice.query.filter_by(is_online=True).all()
    return render_template('dashboard.html', devices=devices)

@app.route('/settings')
def settings():
    """System settings page"""
    network_configs = NetworkConfig.query.all()
    return render_template('settings.html', network_configs=network_configs)

@app.route('/api/devices')
def api_devices():
    """API endpoint to get all devices"""
    devices = BACnetDevice.query.all()
    devices_data = []
    
    for device in devices:
        device_data = {
            'id': device.id,
            'device_id': device.device_id,
            'name': device.name,
            'ip_address': device.ip_address,
            'vendor_name': device.vendor_name,
            'model_name': device.model_name,
            'is_online': device.is_online,
            'last_seen': device.last_seen.isoformat() if device.last_seen else None,
            'object_count': len(device.objects)
        }
        devices_data.append(device_data)
    
    return jsonify(devices_data)

@app.route('/api/devices/<int:device_id>/objects')
def api_device_objects(device_id):
    """API endpoint to get objects for a specific device"""
    device = BACnetDevice.query.get_or_404(device_id)
    objects = BACnetObject.query.filter_by(device_id=device_id).all()
    
    objects_data = []
    for obj in objects:
        obj_data = {
            'id': obj.id,
            'object_type': obj.object_type,
            'object_instance': obj.object_instance,
            'object_name': obj.object_name,
            'present_value': obj.present_value,
            'units': obj.units,
            'last_updated': obj.last_updated.isoformat() if obj.last_updated else None
        }
        objects_data.append(obj_data)
    
    return jsonify(objects_data)

@app.route('/api/objects/<int:object_id>/write', methods=['POST'])
def api_write_object(object_id):
    """API endpoint to write value to an object"""
    try:
        bacnet_obj = BACnetObject.query.get_or_404(object_id)
        device = bacnet_obj.device
        
        data = request.get_json()
        new_value = data.get('value')
        
        if new_value is None:
            return jsonify({'error': 'Value is required'}), 400
        
        # Use BACnet service to write the value
        success = bacnet_service.write_property(
            device.device_id,
            bacnet_obj.object_type,
            bacnet_obj.object_instance,
            new_value
        )
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Value written successfully',
                'object_id': object_id,
                'new_value': new_value
            })
        else:
            return jsonify({'error': 'Failed to write value'}), 500
            
    except Exception as e:
        logger.error(f"Failed to write object value: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/discovery/start', methods=['POST'])
def api_start_discovery():
    """API endpoint to start device discovery"""
    try:
        # Trigger discovery in BACnet service
        import threading
        discovery_thread = threading.Thread(target=bacnet_service.discover_devices)
        discovery_thread.start()
        
        return jsonify({
            'success': True,
            'message': 'Device discovery started'
        })
        
    except Exception as e:
        logger.error(f"Failed to start discovery: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/logs')
def api_logs():
    """API endpoint to get system logs"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    
    logs = DeviceLog.query.order_by(DeviceLog.timestamp.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    logs_data = []
    for log in logs.items:
        log_data = {
            'id': log.id,
            'device_name': log.device.name if log.device else 'Unknown',
            'object_name': log.bacnet_object.object_name if log.bacnet_object else 'N/A',
            'operation': log.operation,
            'old_value': log.old_value,
            'new_value': log.new_value,
            'success': log.success,
            'error_message': log.error_message,
            'timestamp': log.timestamp.isoformat()
        }
        logs_data.append(log_data)
    
    return jsonify({
        'logs': logs_data,
        'has_next': logs.has_next,
        'has_prev': logs.has_prev,
        'total': logs.total
    })

@app.route('/api/network/add', methods=['POST'])
def api_add_network():
    """API endpoint to add network configuration"""
    try:
        data = request.get_json()
        network_range = data.get('network_range')
        description = data.get('description', '')
        
        if not network_range:
            return jsonify({'error': 'Network range is required'}), 400
        
        # Validate network range format
        try:
            import ipaddress
            ipaddress.ip_network(network_range, strict=False)
        except ValueError:
            return jsonify({'error': 'Invalid network range format'}), 400
        
        network_config = NetworkConfig(
            network_range=network_range,
            description=description,
            is_active=True
        )
        
        db.session.add(network_config)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Network configuration added successfully'
        })
        
    except Exception as e:
        logger.error(f"Failed to add network config: {e}")
        return jsonify({'error': str(e)}), 500

# Socket.IO event handlers
@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    logger.info('Client connected')
    emit('connected', {'data': 'Connected to BACnet server'})

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    logger.info('Client disconnected')

@socketio.on('subscribe_device')
def handle_subscribe_device(data):
    """Handle device subscription for real-time updates"""
    device_id = data.get('device_id')
    logger.info(f'Client subscribed to device {device_id}')
    # Join room for device-specific updates
    # join_room(f'device_{device_id}')

@socketio.on('request_object_update')
def handle_request_object_update(data):
    """Handle request for object value update"""
    try:
        object_id = data.get('object_id')
        bacnet_obj = BACnetObject.query.get(object_id)
        
        if bacnet_obj:
            emit('object_value_updated', {
                'object_id': object_id,
                'object_name': bacnet_obj.object_name,
                'present_value': bacnet_obj.present_value,
                'units': bacnet_obj.units,
                'timestamp': bacnet_obj.last_updated.isoformat() if bacnet_obj.last_updated else None
            })
    except Exception as e:
        logger.error(f"Failed to handle object update request: {e}")
        emit('error', {'message': str(e)})

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
