@echo off
echo =======================================
echo   AI Content Moderation System Setup
echo =======================================
echo.

echo 1. Uninstalling problematic packages...
pip uninstall -y torch transformers safetensors torch-audio torch-vision

echo.
echo 2. Installing fixed versions...
pip install torch==2.0.1 --index-url https://download.pytorch.org/whl/cpu
pip install transformers==4.33.0
pip install safetensors==0.3.3

echo.
echo 3. Installing remaining requirements...
pip install -r requirements.txt

echo.
echo 4. Checking installation...
python -c "import torch; print(f'PyTorch version: {torch.__version__}')"
python -c "import transformers; print(f'Transformers version: {transformers.__version__}')"
python -c "import safetensors; print(f'Safetensors version: {safetensors.__version__}')"

echo.
echo Setup complete! Now you can:
echo - Run the backend: python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
echo - Or use the simplified version if Docker isn't running
echo.
echo Check system status at: http://localhost:8000/health
pause
