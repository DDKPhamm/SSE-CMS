# Test Execution Script for CMS Backend
# This script runs all tests and generates coverage reports

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "CMS Backend Test Suite" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& ".\venv\Scripts\Activate.ps1"

# Check if pytest is available
Write-Host "Checking pytest installation..." -ForegroundColor Yellow
python -m pytest --version
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: pytest not found. Installing..." -ForegroundColor Red
    pip install -r requirements.txt
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Running All Tests" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Run all tests with verbose output
python -m pytest -v --tb=short

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Running Tests with Coverage" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Run tests with coverage
python -m pytest --cov=problems --cov=users --cov=organizations --cov-report=term-missing --cov-report=html -v

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "Test Execution Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Coverage report available at: htmlcov/index.html" -ForegroundColor Yellow
Write-Host ""

