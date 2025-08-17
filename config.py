import os
import configparser
from typing import List

class BACnetConfig:
    """Configuration class for BACnet server settings"""
    
    def __init__(self, config_file='bacnet.ini'):
        self.config = configparser.ConfigParser()
        self.config_file = config_file
        self.load_config()
    
    def load_config(self):
        """Load configuration from file or create default"""
        if os.path.exists(self.config_file):
            self.config.read(self.config_file)
        else:
            self.create_default_config()
    
    def create_default_config(self):
        """Create default configuration file"""
        self.config['BACnet'] = {
            'device_id': '999',
            'device_name': 'BACnet Server',
            'vendor_id': '999',
            'vendor_name': 'Python BACnet Server',
            'local_port': '47808',
            'broadcast_address': '255.255.255.255',
            'discovery_timeout': '30',
            'max_apdu_length': '1476'
        }
        
        self.config['Polling'] = {
            'default_interval': '30',
            'enable_auto_polling': 'true',
            'max_concurrent_requests': '10'
        }
        
        self.config['Networks'] = {
            'auto_discover': 'true',
            'manual_ranges': '192.168.1.0/24'
        }
        
        self.config['Web'] = {
            'port': '5000',
            'debug': 'true',
            'real_time_updates': 'true'
        }
        
        self.save_config()
    
    def save_config(self):
        """Save configuration to file"""
        with open(self.config_file, 'w') as configfile:
            self.config.write(configfile)
    
    def get_bacnet_config(self):
        """Get BACnet specific configuration"""
        return {
            'device_id': int(self.config.get('BACnet', 'device_id', fallback='999')),
            'device_name': self.config.get('BACnet', 'device_name', fallback='BACnet Server'),
            'vendor_id': int(self.config.get('BACnet', 'vendor_id', fallback='999')),
            'vendor_name': self.config.get('BACnet', 'vendor_name', fallback='Python BACnet Server'),
            'local_port': int(self.config.get('BACnet', 'local_port', fallback='47808')),
            'broadcast_address': self.config.get('BACnet', 'broadcast_address', fallback='255.255.255.255'),
            'discovery_timeout': int(self.config.get('BACnet', 'discovery_timeout', fallback='30')),
            'max_apdu_length': int(self.config.get('BACnet', 'max_apdu_length', fallback='1476'))
        }
    
    def get_polling_config(self):
        """Get polling configuration"""
        return {
            'default_interval': int(self.config.get('Polling', 'default_interval', fallback='30')),
            'enable_auto_polling': self.config.getboolean('Polling', 'enable_auto_polling', fallback=True),
            'max_concurrent_requests': int(self.config.get('Polling', 'max_concurrent_requests', fallback='10'))
        }
    
    def get_network_ranges(self) -> List[str]:
        """Get configured network ranges"""
        manual_ranges = self.config.get('Networks', 'manual_ranges', fallback='')
        if manual_ranges:
            return [range.strip() for range in manual_ranges.split(',')]
        return []
    
    def get_auto_discover(self) -> bool:
        """Check if auto discovery is enabled"""
        return self.config.getboolean('Networks', 'auto_discover', fallback=True)

# Global config instance
bacnet_config = BACnetConfig()
