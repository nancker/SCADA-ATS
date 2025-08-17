# BACnet Server

## Overview

This is a Python-based BACnet (Building Automation and Control Networks) server application that provides device discovery, monitoring, and management capabilities for building automation systems. The application features a web-based dashboard for real-time monitoring of BACnet devices and their objects, with support for automated polling, device configuration, and historical data logging.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Frontend Architecture
- **Web Framework**: Flask with Jinja2 templating
- **UI Framework**: Bootstrap with dark theme for responsive design
- **Real-time Communication**: Socket.IO for live updates and monitoring
- **Visualization**: Chart.js for real-time data charts and graphs
- **Static Assets**: CSS and JavaScript files for custom styling and dashboard functionality

### Backend Architecture
- **Web Server**: Flask application with WSGI proxy support
- **Database ORM**: SQLAlchemy with declarative base model structure
- **BACnet Protocol**: BAcpypes3 library for BACnet communication and device management
- **Threading Model**: Separate daemon threads for BACnet service and device polling
- **Configuration Management**: INI-based configuration system with automatic default generation

### Data Storage Solutions
- **Primary Database**: SQLite for development (configurable to other databases via DATABASE_URL)
- **Schema Design**: Three main models - BACnetDevice for device metadata, BACnetObject for device properties, and DeviceLog for operation tracking
- **Connection Management**: Connection pooling with automatic reconnection and health checks

### Authentication and Authorization
- **Session Management**: Flask session handling with configurable secret key
- **Security**: Basic session-based authentication (no advanced auth system implemented)

### BACnet Service Architecture
- **Device Discovery**: Automated WHO-IS/I-AM discovery process with configurable network scanning
- **Polling System**: Configurable polling intervals for device objects with concurrent request limiting
- **Real-time Updates**: Socket.IO integration for live device status and value updates
- **Error Handling**: Comprehensive logging and error tracking with device offline detection

## External Dependencies

### Core Libraries
- **Flask**: Web framework and routing
- **Flask-SQLAlchemy**: Database ORM and model management
- **Flask-SocketIO**: Real-time bidirectional communication
- **BAcpypes3**: BACnet protocol implementation and device communication

### Frontend Dependencies
- **Bootstrap**: UI framework with dark theme support
- **Font Awesome**: Icon library for interface elements
- **Chart.js**: Real-time charting and data visualization
- **Socket.IO Client**: Frontend real-time communication

### Configuration and Deployment
- **Werkzeug ProxyFix**: Proxy header handling for deployment
- **Python ConfigParser**: INI file configuration management
- **Threading**: Python threading for concurrent BACnet operations

### Network and Protocol
- **BACnet/IP**: Standard building automation protocol over IP networks
- **UDP Socket Communication**: Low-level network communication for BACnet discovery
- **IP Address Management**: Network scanning and device IP tracking