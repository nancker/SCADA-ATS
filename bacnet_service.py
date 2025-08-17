import asyncio
import logging
import threading
import time
import ipaddress
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any

# BACnet imports - commented out as bacpypes3 is not available in this environment
# from bacpypes3.core import run
# from bacpypes3.app import Application
# from bacpypes3.local.device import DeviceObject
# from bacpypes3.basetypes import ServicesSupported
# from bacpypes3.primitivedata import Unsigned, CharacterString
# from bacpypes3.constructeddata import ArrayOf
# from bacpypes3.object import AnalogInputObject, BinaryInputObject, AnalogOutputObject, BinaryOutputObject
# from bacpypes3.pdu import Address
# from bacpypes3.apdu import WhoIsRequest, IAmRequest, ReadPropertyRequest, WritePropertyRequest

from config import bacnet_config

logger = logging.getLogger(__name__)

class BACnetService:
    """Main BACnet service class for device discovery and communication"""
    
    def __init__(self, socketio, database):
        self.socketio = socketio
        self.db = database
        self.app = None
        self.discovered_devices = {}
        self.polling_tasks = {}
        self.running = False
        # Initialize config with default values
        try:
            self.config = bacnet_config.get_bacnet_config()
            self.polling_config = bacnet_config.get_polling_config()
        except Exception as e:
            logger.warning(f"Failed to load config: {e}, using defaults")
            self.config = {
                'device_id': 999,
                'device_name': 'BACnet Server',
                'vendor_id': 999,
                'vendor_name': 'Python BACnet Server',
                'local_port': 47808,
                'broadcast_address': '255.255.255.255',
                'discovery_timeout': 30,
                'max_apdu_length': 1476
            }
            self.polling_config = {
                'default_interval': 30,
                'enable_auto_polling': True,
                'max_concurrent_requests': 10
            }
        
    def start_service(self):
        """Start the BACnet service"""
        try:
            self.running = True
            logger.info("Starting BACnet service...")
            
            # Initialize BACnet application
            self.init_bacnet_app()
            
            # Start discovery process
            threading.Thread(target=self.start_discovery, daemon=True).start()
            
            # Start polling process
            if self.polling_config['enable_auto_polling']:
                threading.Thread(target=self.start_polling, daemon=True).start()
                
            logger.info("BACnet service started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start BACnet service: {e}")
            
    def init_bacnet_app(self):
        """Initialize BACnet application (simulated for demo)"""
        try:
            # Note: Real BACnet initialization would use bacpypes3 library
            # For now, we'll simulate the application initialization
            self.app = {
                'device_id': self.config['device_id'],
                'device_name': self.config['device_name'],
                'vendor_id': self.config['vendor_id'],
                'vendor_name': self.config['vendor_name'],
                'local_port': self.config['local_port']
            }
            
            logger.info(f"BACnet device simulated: {self.config['device_name']} (ID: {self.config['device_id']})")
            
        except Exception as e:
            logger.error(f"Failed to initialize BACnet application: {e}")
            raise
    
    def start_discovery(self):
        """Start device discovery process"""
        while self.running:
            try:
                self.discover_devices()
                time.sleep(self.config['discovery_timeout'])
            except Exception as e:
                logger.error(f"Discovery error: {e}")
                time.sleep(10)
    
    def discover_devices(self):
        """Discover BACnet devices on the network"""
        try:
            logger.info("Starting device discovery...")
            
            # Note: Real implementation would use BACnet stack 
            # For demo purposes, we'll simulate device discovery
            self.send_who_is_request()
            
            # Emit discovery status to web interface
            self.socketio.emit('discovery_started', {'timestamp': datetime.now().isoformat()})
            
        except Exception as e:
            logger.error(f"Device discovery failed: {e}")
    
    def send_who_is_request(self):
        """Send Who-Is request and process I-Am responses"""
        # This is a simplified implementation
        # In production, this would properly use bacpypes3 networking
        
        # Simulate discovered devices for demo purposes
        # In real implementation, this would process actual I-Am responses
        sample_devices = [
            {
                'device_id': 12345,
                'name': 'HVAC Controller 1',
                'ip_address': '192.168.1.100',
                'vendor_name': 'Example Vendor',
                'model_name': 'Model ABC-123'
            },
            {
                'device_id': 12346,
                'name': 'Lighting Panel',
                'ip_address': '192.168.1.101',
                'vendor_name': 'Light Systems Inc',
                'model_name': 'LP-500'
            }
        ]
        
        for device_info in sample_devices:
            self.process_i_am_response(device_info)
    
    def process_i_am_response(self, device_info):
        """Process I-Am response from discovered device"""
        try:
            # Import models here to avoid circular imports
            from models import BACnetDevice, DeviceLog
            from app import app
            
            with app.app_context():
                with self.db.session.begin():
                    # Check if device already exists
                    existing_device = BACnetDevice.query.filter_by(
                        device_id=device_info['device_id']
                    ).first()
                
                    if existing_device:
                        # Update last seen time
                        existing_device.last_seen = datetime.utcnow()
                        existing_device.is_online = True
                        device = existing_device
                    else:
                        # Create new device
                        device = BACnetDevice(
                            device_id=device_info['device_id'],
                            name=device_info['name'],
                            ip_address=device_info['ip_address'],
                            vendor_name=device_info.get('vendor_name', 'Unknown'),
                            model_name=device_info.get('model_name', 'Unknown'),
                            last_seen=datetime.utcnow(),
                            is_online=True
                        )
                        self.db.session.add(device)
                        
                        # Create log entry
                        log_entry = DeviceLog(
                            device_id=device.id,
                            operation='discovery',
                            success=True,
                            timestamp=datetime.utcnow()
                        )
                        self.db.session.add(log_entry)
                    
                    self.db.session.commit()
                    
                    # Discover objects for this device
                    self.discover_device_objects(device)
                    
                    # Emit to web interface
                    self.socketio.emit('device_discovered', {
                        'device_id': device.device_id,
                        'name': device.name,
                        'ip_address': device.ip_address,
                        'is_new': existing_device is None
                    })
                    
                    logger.info(f"Processed device: {device.name} ({device.ip_address})")
                
        except Exception as e:
            logger.error(f"Failed to process I-Am response: {e}")
    
    def discover_device_objects(self, device):
        """Discover objects for a specific device"""
        try:
            # Import models here to avoid circular imports
            from models import BACnetObject
            
            # Simulate object discovery
            # In real implementation, this would read the device's object list
            sample_objects = [
                {
                    'object_type': 'analogInput',
                    'object_instance': 1,
                    'object_name': 'Temperature Sensor',
                    'present_value': '22.5',
                    'units': 'degreesCelsius'
                },
                {
                    'object_type': 'binaryInput',
                    'object_instance': 1,
                    'object_name': 'Door Status',
                    'present_value': 'active',
                    'units': None
                },
                {
                    'object_type': 'analogOutput',
                    'object_instance': 1,
                    'object_name': 'Setpoint',
                    'present_value': '24.0',
                    'units': 'degreesCelsius'
                }
            ]
            
            with self.db.session.begin():
                for obj_info in sample_objects:
                    # Check if object already exists
                    existing_obj = BACnetObject.query.filter_by(
                        device_id=device.id,
                        object_type=obj_info['object_type'],
                        object_instance=obj_info['object_instance']
                    ).first()
                    
                    if not existing_obj:
                        bacnet_obj = BACnetObject(
                            device_id=device.id,
                            object_type=obj_info['object_type'],
                            object_instance=obj_info['object_instance'],
                            object_name=obj_info['object_name'],
                            present_value=obj_info['present_value'],
                            units=obj_info.get('units'),
                            last_updated=datetime.utcnow()
                        )
                        self.db.session.add(bacnet_obj)
                
                self.db.session.commit()
                
        except Exception as e:
            logger.error(f"Failed to discover objects for device {device.name}: {e}")
    
    def start_polling(self):
        """Start polling process for configured objects"""
        while self.running:
            try:
                self.poll_devices()
                time.sleep(self.polling_config['default_interval'])
            except Exception as e:
                logger.error(f"Polling error: {e}")
                time.sleep(5)
    
    def poll_devices(self):
        """Poll all configured devices for value updates"""
        try:
            # Import models here to avoid circular imports
            from models import BACnetDevice, BACnetObject
            from app import app
            
            # Use application context for database operations
            with app.app_context():
                devices = BACnetDevice.query.filter_by(is_online=True).all()
            
                for device in devices:
                    objects = BACnetObject.query.filter_by(device_id=device.id).all()
                    
                    for obj in objects:
                        self.poll_object_value(device, obj)
                    
        except Exception as e:
            logger.error(f"Failed to poll devices: {e}")
    
    def poll_object_value(self, device, bacnet_obj):
        """Poll a specific object for its current value"""
        try:
            # Simulate reading object value
            # In real implementation, this would send ReadPropertyRequest
            import random
            
            if bacnet_obj.object_type == 'analogInput':
                # Simulate temperature fluctuation
                base_value = float(bacnet_obj.present_value or 20.0)
                new_value = str(round(base_value + random.uniform(-2.0, 2.0), 1))
            elif bacnet_obj.object_type == 'binaryInput':
                # Simulate binary state changes
                new_value = 'active' if random.choice([True, False]) else 'inactive'
            else:
                # Keep existing value for outputs
                new_value = bacnet_obj.present_value
            
            # Update object if value changed
            if new_value != bacnet_obj.present_value:
                old_value = bacnet_obj.present_value
                bacnet_obj.present_value = new_value
                bacnet_obj.last_updated = datetime.utcnow()
                
                self.db.session.commit()
                
                # Import DeviceLog for logging
                from models import DeviceLog
                
                # Create log entry
                log_entry = DeviceLog(
                    device_id=device.id,
                    object_id=bacnet_obj.id,
                    operation='read',
                    old_value=old_value,
                    new_value=new_value,
                    success=True,
                    timestamp=datetime.utcnow()
                )
                self.db.session.add(log_entry)
                self.db.session.commit()
                
                # Emit real-time update
                self.socketio.emit('object_value_updated', {
                    'device_id': device.device_id,
                    'object_type': bacnet_obj.object_type,
                    'object_instance': bacnet_obj.object_instance,
                    'object_name': bacnet_obj.object_name,
                    'old_value': old_value,
                    'new_value': new_value,
                    'timestamp': datetime.utcnow().isoformat()
                })
                
        except Exception as e:
            logger.error(f"Failed to poll object {bacnet_obj.object_name}: {e}")
    
    def read_property(self, device_id, object_type, object_instance, property_name='presentValue'):
        """Read property from a BACnet object"""
        try:
            # Import models here to avoid circular imports
            from models import BACnetDevice, BACnetObject
            
            # In real implementation, this would send ReadPropertyRequest
            device = BACnetDevice.query.filter_by(device_id=device_id).first()
            if not device:
                raise ValueError(f"Device {device_id} not found")
            
            bacnet_obj = BACnetObject.query.filter_by(
                device_id=device.id,
                object_type=object_type,
                object_instance=object_instance
            ).first()
            
            if not bacnet_obj:
                raise ValueError(f"Object {object_type}:{object_instance} not found")
            
            # Return current value
            return bacnet_obj.present_value
            
        except Exception as e:
            logger.error(f"Failed to read property: {e}")
            raise
    
    def write_property(self, device_id, object_type, object_instance, value, property_name='presentValue'):
        """Write property to a BACnet object"""
        try:
            # Import models here to avoid circular imports
            from models import BACnetDevice, BACnetObject, DeviceLog
            
            # In real implementation, this would send WritePropertyRequest
            device = BACnetDevice.query.filter_by(device_id=device_id).first()
            if not device:
                raise ValueError(f"Device {device_id} not found")
            
            bacnet_obj = BACnetObject.query.filter_by(
                device_id=device.id,
                object_type=object_type,
                object_instance=object_instance
            ).first()
            
            if not bacnet_obj:
                raise ValueError(f"Object {object_type}:{object_instance} not found")
            
            # Update value
            old_value = bacnet_obj.present_value
            bacnet_obj.present_value = str(value)
            bacnet_obj.last_updated = datetime.utcnow()
            
            self.db.session.commit()
            
            # Create log entry
            log_entry = DeviceLog(
                device_id=device.id,
                object_id=bacnet_obj.id,
                operation='write',
                old_value=old_value,
                new_value=str(value),
                success=True,
                timestamp=datetime.utcnow()
            )
            self.db.session.add(log_entry)
            self.db.session.commit()
            
            # Emit real-time update
            self.socketio.emit('object_value_updated', {
                'device_id': device.device_id,
                'object_type': bacnet_obj.object_type,
                'object_instance': bacnet_obj.object_instance,
                'object_name': bacnet_obj.object_name,
                'old_value': old_value,
                'new_value': str(value),
                'timestamp': datetime.utcnow().isoformat(),
                'operation': 'write'
            })
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to write property: {e}")
            
            # Import DeviceLog for error logging
            from models import DeviceLog
            
            # Create error log entry if we have device info
            try:
                device_id_val = device.id if 'device' in locals() and device else None
                object_id_val = bacnet_obj.id if 'bacnet_obj' in locals() and bacnet_obj else None
                
                log_entry = DeviceLog(
                    device_id=device_id_val,
                    object_id=object_id_val,
                    operation='write',
                    new_value=str(value),
                    success=False,
                    error_message=str(e),
                    timestamp=datetime.utcnow()
                )
                self.db.session.add(log_entry)
                self.db.session.commit()
            except Exception as log_error:
                logger.error(f"Failed to create error log: {log_error}")
            
            raise
    
    def stop_service(self):
        """Stop the BACnet service"""
        self.running = False
        logger.info("BACnet service stopped")
