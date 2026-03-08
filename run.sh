#!/bin/bash
# FriendShare Production Run Script
# Usage: ./run.sh [start|stop|restart|status]

set -e

# Configuration
APP_NAME="friendshare"
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$APP_DIR/venv"
PID_FILE="$APP_DIR/$APP_NAME.pid"
LOG_FILE="$APP_DIR/$APP_NAME.log"
ERROR_LOG="$APP_DIR/$APP_NAME.error.log"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-5000}"
WORKERS="${WORKERS:-4}"
THREADS="${THREADS:-2}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_python() {
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    elif command -v python &> /dev/null; then
        PYTHON_CMD="python"
    else
        log_error "Python not found. Please install Python 3.11+"
        exit 1
    fi
    
    # Check Python version
    version=$($PYTHON_CMD -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
    major=$(echo $version | cut -d. -f1)
    minor=$(echo $version | cut -d. -f2)
    
    if [ "$major" -lt 3 ] || ([ "$major" -eq 3 ] && [ "$minor" -lt 11 ]); then
        log_error "Python 3.11+ required, found $version"
        exit 1
    fi
    
    log_info "Using Python: $PYTHON_CMD (version $version)"
}

setup_venv() {
    if [ ! -d "$VENV_DIR" ]; then
        log_info "Creating virtual environment..."
        $PYTHON_CMD -m venv $VENV_DIR
    fi
    
    source "$VENV_DIR/bin/activate"
    log_info "Virtual environment activated"
}

install_deps() {
    log_info "Installing dependencies..."
    pip install --upgrade pip
    pip install -r "$APP_DIR/requirements.txt"
    log_info "Dependencies installed"
}

check_env() {
    if [ ! -f "$APP_DIR/.env" ]; then
        log_warn ".env file not found. Copying from .env.example..."
        cp "$APP_DIR/.env.example" "$APP_DIR/.env"
        log_warn "Please edit .env file with your configuration"
    fi
    
    # Load environment variables
    if [ -f "$APP_DIR/.env" ]; then
        export $(grep -v '^#' "$APP_DIR/.env" | xargs)
    fi
}

start() {
    if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        log_warn "Application is already running (PID: $(cat $PID_FILE))"
        exit 0
    fi
    
    log_info "Starting FriendShare..."
    log_info "Host: $HOST, Port: $PORT, Workers: $WORKERS"
    
    # Create upload directory
    mkdir -p "$APP_DIR/static/uploads"
    
    # Start gunicorn
    cd "$APP_DIR"
    gunicorn \
        --bind "$HOST:$PORT" \
        --workers $WORKERS \
        --threads $THREADS \
        --pid "$PID_FILE" \
        --access-logfile "$LOG_FILE" \
        --error-logfile "$ERROR_LOG" \
        --daemon \
        app:app
    
    sleep 2
    
    if [ -f "$PID_FILE" ]; then
        log_info "FriendShare started successfully (PID: $(cat $PID_FILE))"
        log_info "Access the application at http://localhost:$PORT"
    else
        log_error "Failed to start FriendShare. Check $ERROR_LOG for details"
        exit 1
    fi
}

stop() {
    if [ -f "$PID_FILE" ]; then
        pid=$(cat "$PID_FILE")
        if kill -0 "$pid" 2>/dev/null; then
            log_info "Stopping FriendShare (PID: $pid)..."
            kill "$pid"
            rm -f "$PID_FILE"
            log_info "FriendShare stopped"
        else
            log_warn "Process not running, removing stale PID file"
            rm -f "$PID_FILE"
        fi
    else
        log_warn "FriendShare is not running"
    fi
}

restart() {
    stop
    sleep 2
    start
}

status() {
    if [ -f "$PID_FILE" ] && kill -0 $(cat "$PID_FILE") 2>/dev/null; then
        log_info "FriendShare is running (PID: $(cat $PID_FILE))"
        log_info "Host: $HOST, Port: $PORT"
    else
        log_warn "FriendShare is not running"
    fi
}

setup() {
    log_info "Setting up FriendShare..."
    check_python
    setup_venv
    install_deps
    check_env
    log_info "Setup complete!"
    log_warn "Edit .env file with your configuration before starting"
}

# Main
case "${1:-}" in
    start)
        check_env
        start
        ;;
    stop)
        stop
        ;;
    restart)
        check_env
        restart
        ;;
    status)
        status
        ;;
    setup)
        setup
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|setup}"
        echo ""
        echo "Commands:"
        echo "  setup   - Install dependencies and create virtual environment"
        echo "  start   - Start the application"
        echo "  stop    - Stop the application"
        echo "  restart - Restart the application"
        echo "  status  - Check application status"
        echo ""
        echo "Environment variables:"
        echo "  HOST     - Server host (default: 0.0.0.0)"
        echo "  PORT     - Server port (default: 5000)"
        echo "  WORKERS  - Number of workers (default: 4)"
        echo "  THREADS  - Number of threads per worker (default: 2)"
        exit 1
        ;;
esac
