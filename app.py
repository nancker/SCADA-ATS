import os
import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "bacnet-server-secret-key")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///bacnet_server.db")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}

# Initialize extensions
db.init_app(app)
socketio = SocketIO(app, cors_allowed_origins="*", logger=True, engineio_logger=True)

# Initialize BACnet service variable
bacnet_service = None

with app.app_context():
    # Import models first
    import models
    
    # Import and initialize BACnet service
    from bacnet_service import BACnetService
    bacnet_service = BACnetService(socketio, db)
    
    # Now import routes (after bacnet_service is available)
    import routes
    
    # Create all tables
    db.create_all()

# Start BACnet service
import threading
bacnet_thread = threading.Thread(target=bacnet_service.start_service, daemon=True)
bacnet_thread.start()
