from app import db
from datetime import datetime
from sqlalchemy import JSON

class BACnetDevice(db.Model):
    """Model for storing discovered BACnet devices"""
    __tablename__ = 'bacnet_device'
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, nullable=False, unique=True)
    name = db.Column(db.String(100), nullable=False)
    ip_address = db.Column(db.String(15), nullable=False)
    port = db.Column(db.Integer, default=47808)
    vendor_name = db.Column(db.String(100))
    model_name = db.Column(db.String(100))
    description = db.Column(db.Text)
    last_seen = db.Column(db.DateTime, default=datetime.utcnow)
    is_online = db.Column(db.Boolean, default=True)
    objects_data = db.Column(JSON)  # Store object list and properties
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<BACnetDevice {self.name} ({self.ip_address})>'

class BACnetObject(db.Model):
    """Model for storing BACnet objects from devices"""
    __tablename__ = 'bacnet_object'
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('bacnet_device.id'), nullable=False)
    object_type = db.Column(db.String(50), nullable=False)
    object_instance = db.Column(db.Integer, nullable=False)
    object_name = db.Column(db.String(100))
    present_value = db.Column(db.String(100))
    units = db.Column(db.String(50))
    description = db.Column(db.Text)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    
    device = db.relationship('BACnetDevice', backref=db.backref('objects', lazy=True))
    
    def __repr__(self):
        return f'<BACnetObject {self.object_type}:{self.object_instance}>'

class DeviceLog(db.Model):
    """Model for logging device operations"""
    __tablename__ = 'device_log'
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('bacnet_device.id'))
    object_id = db.Column(db.Integer, db.ForeignKey('bacnet_object.id'))
    operation = db.Column(db.String(20), nullable=False)  # 'read', 'write', 'discovery'
    old_value = db.Column(db.String(100))
    new_value = db.Column(db.String(100))
    success = db.Column(db.Boolean, default=True)
    error_message = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    device = db.relationship('BACnetDevice', backref=db.backref('logs', lazy=True))
    bacnet_object = db.relationship('BACnetObject', backref=db.backref('logs', lazy=True))

class NetworkConfig(db.Model):
    """Model for storing network configuration"""
    __tablename__ = 'network_config'
    id = db.Column(db.Integer, primary_key=True)
    network_range = db.Column(db.String(50), nullable=False)  # e.g., "192.168.1.0/24"
    is_active = db.Column(db.Boolean, default=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class PollingConfig(db.Model):
    """Model for storing polling configuration"""
    __tablename__ = 'polling_config'
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('bacnet_device.id'))
    object_id = db.Column(db.Integer, db.ForeignKey('bacnet_object.id'))
    polling_interval = db.Column(db.Integer, default=30)  # seconds
    is_enabled = db.Column(db.Boolean, default=True)
    last_polled = db.Column(db.DateTime)
    
    device = db.relationship('BACnetDevice')
    bacnet_object = db.relationship('BACnetObject')
