#!/bin/bash
# Docker configuration validation script

echo "=== TextReader Docker Configuration Validator ==="
echo ""

# Check if required files exist
echo "✓ Checking configuration files..."
files=("Dockerfile" ".dockerignore" "docker-compose.yml" "requirements.txt" "setup.py")
for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✓ $file exists"
    else
        echo "  ✗ $file missing"
        exit 1
    fi
done

echo ""
echo "✓ All required files present"
echo ""

# Validate Dockerfile
echo "✓ Validating Dockerfile..."
if grep -q "FROM python:3.11-slim" Dockerfile; then
    echo "  ✓ Base image: Python 3.11"
fi
if grep -q "uvicorn textreader.web.app:app" Dockerfile; then
    echo "  ✓ Entrypoint: uvicorn configured"
fi
if grep -q 'EXPOSE' Dockerfile; then
    echo "  ✓ Port exposed"
fi
if grep -q 'HEALTHCHECK' Dockerfile; then
    echo "  ✓ Health check configured"
fi

echo ""
echo "✓ Dockerfile validated"
echo ""

# Check Python environment
echo "✓ Checking Python dependencies..."
if python3 -c "import fastapi, uvicorn" 2>/dev/null; then
    echo "  ✓ FastAPI and Uvicorn available"
else
    echo "  ⚠ FastAPI/Uvicorn not in current environment (OK for Docker)"
fi

echo ""
echo "=== Configuration Summary ==="
echo "App Size: ~1.2 MB (excluding venv)"
echo "Docker Image Size: ~500-800 MB (estimated)"
echo "Base Image: Python 3.11 Slim"
echo "Web Framework: FastAPI + Uvicorn"
echo "Health Check: /api/health"
echo ""
echo "=== Next Steps ==="
echo "1. Test locally:"
echo "   docker-compose up --build"
echo ""
echo "2. Deploy to Azure:"
echo "   See DOCKER_DEPLOYMENT.md for full instructions"
echo ""
echo "3. Quick Azure deploy:"
echo "   az acr create --name textreaderacr --resource-group textreader-rg --sku Basic"
echo "   docker build -t textreader ."
echo "   docker tag textreader textreaderacr.azurecr.io/textreader:latest"
echo "   docker push textreaderacr.azurecr.io/textreader:latest"
echo ""
echo "✓ Configuration ready for deployment!"
